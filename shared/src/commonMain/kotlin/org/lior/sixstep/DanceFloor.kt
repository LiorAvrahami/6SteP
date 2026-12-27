package org.lior.sixstep

import kotlin.math.floor
import kotlin.math.roundToInt

/** What the dance floor needs from the sound: the music laid along the dance, the drums, the voice. The Android app's
 *  Playback and the web front's player both are one. Beats are dance beats: 0 is the first count of the piece. */
interface FloorPlayer {
    val playing: Boolean
    val muted: Boolean
    /** a track's key, MusicPlan.ALL or MusicPlan.SHUFFLE */
    val song: String
    val bpmOffset: Int
    val tracks: List<Track>
    /** the user can add songs of their own here (FloorHost.addSong opens the window for it) */
    val canAddSongs: Boolean get() = false
    /** the music that was asked for is still being fetched or unpacked: the dance waits on the step it starts from */
    val loading: Boolean
    /** the dance beat now; until the music has really started, the beat it starts from */
    fun beatNow(): Double
    /** the tempo danced (BPM): what plays, or what would play first */
    fun bpm(): Double
    fun currentTrack(): Track?
    /** where the "&" falls in the track that plays (or would play first), or null when there is no track */
    fun swing(): Double?
    /** play from dance beat b, everything made afresh */
    fun play(b: Double)
    /** stop and forget everything that was playing */
    fun stop()
    fun setMuted(m: Boolean)
    fun chooseSong(key: String)
    fun setBpmOffset(off: Int)
    /** phrases that will be spoken, so that they can be made ready */
    fun prefetch(texts: Collection<String>)
    fun speak(text: String)
    /** where a track may start: the first element start at or after a dance beat; null after the end of the piece */
    var boundaryAfter: (Double) -> Double?
    /** the song or the tempo changed */
    var onChange: (() -> Unit)?
    /** something else took the sound (a call): the floor pauses */
    var onFocusLoss: (() -> Unit)?
    var onMessage: ((String) -> Unit)?
    /** the settings page may have changed since */
    fun readSettings()
    fun release()
}

/** What the dance floor needs from the screen it is shown on. */
interface FloorHost {
    /** a steady clock, in milliseconds */
    fun nowMs(): Double
    /** call back once, at the screen's next frame */
    fun nextFrame(callback: () -> Unit)
    fun show(scene: Scene)
    /** the bottom bar's pictures and its annotations (the stop each starts at, its words) */
    fun strip(cells: List<StepCell>, callouts: List<Pair<Int, String>>)
    /** the stop that is framed in the bottom bar; -1 for none */
    fun stripCurrent(k: Int)
    fun stripScrollTo(k: Int, animate: Boolean)
    /** keep stop k in the middle of the bottom bar while the dance plays (unless the user is handling the bar) */
    fun stripFollow(k: Int)
    /** slide the top and bottom bars in or out */
    fun bars(shown: Boolean)
    /** the play, mute, tempo and song buttons have something new to show */
    fun buttons()
    fun message(text: String)
    /** the window in which the user adds a song of their own (the song menu's "Upload…") */
    fun addSong() {}
    /** the settings' choice: how many beats the dancers step in place before a part that a swipe went to while a composition plays, 0, 2 or 4 (user
     *  2026-12-27: "make this a setting, 0, 2, or 4 beats for these fillers"; since 2026-11-21 it could be switched off). Asked at every swipe, so
     *  that a change on the settings page counts at once. The screen keeps it under DanceFloor.LEAD_KEY and reads it with DanceFloor.leadBeats. */
    val leadBeats: Int get() = 2
    /** Has the user done this at least once (`what`: a Hint's key)? Kept for good by the screen, in the app's
     *  preferences or the browser's storage, so that the hint for it never shows again (user 2026-11-21: "until they
     *  like clear their cookies or whatever, I want these hints to not exist"). A screen that keeps nothing says yes
     *  to everything, and so shows no hints. */
    fun knows(what: String): Boolean = true
    /** the user has just done it: remember that */
    fun learned(what: String) {}
    /** the hint to show over the floor now (HintPainter draws it), or none. The screen starts the hint's clock at this
     *  call (HintPainter counts from it). Also called again with the same hint when the user has touched the screen
     *  (DanceFloor.touched): the clock starts again. `first`: seconds from now to the hint's first showing, which the
     *  floor decides (its own wait, HintPainter.delay; longer in the first HintPainter.FIRST seconds after the floor
     *  opened; a second for the swipe down right after a pause, and for the swipe to the side right after the swipe
     *  that brought the bars, but those too not in the first FIRST seconds); the screen passes it to HintPainter. */
    fun hint(hint: Hint?, first: Double) {}
}

/** The one dance floor (the user's layout draft, 2026-10-28): every element, building block and composition is danced
 *  here, the daily exercise included. This is all of it that does not depend on the screen: the fronts (the Android
 *  activity, the web page) pass on the gestures and draw what it shows.
 *
 *  Swipe left or right: the next or previous step. There is one way of stepping (user 2026-11-17): the feet travel to
 *  the step, and once they are there dashed arrows show the path each foot that stepped came by, with a small round
 *  arrow where a foot turns more than a quarter turn (both dancers at once). A swipe down or up: the top and bottom
 *  bars come, and the next such swipe sends them away. A tap on the floor, or the play button: play when the dance stands, pause when it plays (user
 *  2026-11-21: "a single tap is enough" to pause, and "a single tap ... to continue playing the dance instead of a
 *  double tap"); play closes the bars. A swipe while playing jumps to the next part, or back to the start of this one
 *  (the previous one in its first 2 s).
 *  Bottom bar: every step of the piece, the current one framed, the annotations pointing at where they start; a tap on
 *  a step goes there. While a composition plays, each annotation (a "say:" text, the name of an entry) comes up at the
 *  top, and is read aloud, 2 beats before its element starts, and goes away just as the element starts. The voice says
 *  how many times an entry repeats; the screen never does.
 *  A swipe to a part of a composition that plays does not drop the dancers into the part: for two beats they stand where
 *  the part starts and step in place, a step on each beat, and then the part begins (user 2026-12-27: "just step in place
 *  over 2 beats"; the settings page offers 0, 2 or 4 beats; see LeadIn). The part's name is written all the while and not
 *  read aloud.
 *  Compositions play once to the end; elements and building blocks loop (chained so that the last beat flows into the
 *  first when they close on themselves, or into the version of itself that goes on, see goesOn; otherwise from the start
 *  position again after two beats). */
class DanceFloor(
    private val data: DanceData, store: CompositionStore,
    kind: String, private val name: String, variant: Int, private val autoplay: Boolean,
    private val pb: FloorPlayer, private val host: FloorHost
) {
    companion object {
        const val ANNOUNCE_LEAD = 2.0         // an annotation comes up this many beats before its element starts, and goes as it starts (user 2026-11-16)
        const val MIN_NOTICE = 0.5            // with less time than this left before its element, it is not written at all (too short to read)
        val TIMES = Regex(",\\s*\\d+\\s+times\\s*$")   // how often an entry repeats, as the voice says it: never written on the screen
        const val BACK_REPLAY_SECONDS = 2.0   // swipe right in the first 2 s of a part goes to the previous one (as in Workout Instructinator)
        const val LOOP_REST = 2.0             // beats of the start position before a piece that does not close is danced again
        const val CHAIN_BEATS = 1200.0        // a piece that closes is chained to about this long for play
        // stepping by hand: the feet's travel to the next stop takes this long, in beats of the music at the chosen tempo,
        // whatever the step (user 2026-11-17: a travel as long as its step made the half steps fast and the whole steps
        // slow, which was mostly confusing)
        const val STEP_BEATS = 1.0 / 3.0
        const val UPLOAD = "upload"           // the song menu's line that adds a song: not a song
        val LEADS = listOf(0, 2, 4)           // the choices for the beats in place before a part that a swipe went to (FloorHost.leadBeats)
        const val VIEW = 60.0                 // cm from the lowest to the highest foot that the camera shows well under an annotation (LeadIn.view)
        const val LEAD_KEY = "lead_beats"     // under which the app's preferences and the browser's storage keep it
        /** what counts: the choice that was made, else 2, or 0 where the user had switched the lead-in off while it was a switch ("lead_in", 2026-11-21 to 2026-12-27) */
        fun leadBeats(chosen: Int, wasOn: Boolean): Int = if (chosen in LEADS) chosen else if (wasOn) 2 else 0
    }

    /** a line of the tempo or the song menu. `key`: what the line stands for (a song menu's); a line that is not
     *  `checkable` does something instead of being chosen (the song menu's "Upload…") */
    class Choice(val label: String, val checked: Boolean, val key: String = "", val checkable: Boolean = true)

    val piece: Piece? = Piece.find(data, store, kind, name, variant)
    /** why there is nothing to dance, when there is not */
    var error: String? = null
        private set

    private var tl: Timeline? = null              // the piece danced once: what the swipes and the strip go through
    private var playTl: Timeline? = null          // what plays: the piece itself, or chained into a long loop
    private var loopBeats = 0.0                   // one loop in playTl (the piece and the triple steps that close it); 0: not chained
    private var loopStart = 0.0                   // the beat of the piece at which a loop begins again: its beginning, or later (goesOn)
    private var period = 0.0                      // a piece that does not close: danced again every `period` beats
    private var playStarts = DoubleArray(0)       // the element starts of playTl
    private var stops: List<Double> = emptyList()
    private var parts: List<Double> = emptyList() // where the swipes jump while playing, in beats of the piece
    private var idx = 0
    var playing = false
        private set
    private var hold = Double.NEGATIVE_INFINITY   // the dancers wait here until the clock reaches it (a count-in)
    private var pausedClock = Double.NaN          // the clock beat of the last pause: only which loop we are in
    var barsShown = false
        private set
    private var stripCurrent = -1
    private var cues: List<Pair<Double, CElement>> = emptyList()   // a composition's annotations: (its element's start, the element), in order
    private var lastCue = -1                             // the last annotation that has come up, or whose element is under way
    private var jumpLead = 0.0                           // a swipe lands this many beats before a part: where its annotation comes up (compositions)
    private var silentUntil = Double.NEGATIVE_INFINITY   // a jump's part (an element starting by this beat) is shown, not read aloud
    private var banner: String? = null
    private var bannerUntil = Double.NEGATIVE_INFINITY

    /** the feet under way from one stop to the next: the dance from beat `from` to beat `to`, shown from t0 over ms */
    private class Travel(val from: Double, val to: Double, val stop: Double, val t0: Double, val ms: Double)
    private var travel: Travel? = null
    /** the feet are on their way to a stop (after a swipe, not playing) */
    val travelling: Boolean get() = travel != null
    private var frameAsked = false
    private var released = false
    private var hint: Hint? = null                // the hint the screen was last told to show
    private var openedAt = Double.NaN             // when the floor opened (host.nowMs): no hint in the first HintPainter.FIRST seconds
    private var justPaused = false                // the dance has just been paused: the swipe-down hint comes a second later
    private var justBrought = false               // a swipe has just brought the bars: the swipe-to-the-side hint comes a second later
    private var swing = Piece.SWING

    /** The dancers' way into a part that a swipe went to while a composition plays: for the 2 or 4 beats of the settings they stand where the part starts and
     *  step in place, beginning with the foot that is free there, so that the same foot is free again when the part starts. A step on each beat (user
     *  2026-12-27: "just step in place over 2 beats"); 4 beats in a dance that has triple steps are two of them (3 & 4, 5 & 6; user 2026-11-21: "just 2
     *  triple steps ... completely in place. The legs don't need to move at all. So wherever the legs are at the beginning of the element that we just
     *  swiped to, in place ... You just change the weight from one leg to the other ... It's more like a pause, and it's connected to the beat"). (Before
     *  that there were rock triple triples for a morning, and for the Charleston its basic for a day.)
     *  `tl` is that: each dancer's weight changes written as steps that land where the foot already stands, on the clock's own beats and at the
     *  composition's own places, with the part's first element behind them, so that the foot of the part's first step is seen leaving for it. Nothing is
     *  composed: no element is put into the composition. The clock and the music simply run through the beats before the part.
     *  `from`: the beat it begins on. `until`: from this beat on each dancer has landed once in the part, and the composition's own picture takes over. A
     *  dancer who waits at the part's beginning, or whose foot was out in a touch or a kick before it, stands until then where the lead-in left them.
     *  `view`: what the camera has in view meanwhile: where they stand and, if that is near, where each of them goes first (Scene.clear). */
    private class LeadIn(val tl: Timeline, val from: Double, val until: Double, val view: List<Placement>)

    /** what the dancers do on their way into a part: the places they stand at, their steps on the clock's own beats, and the elements these are */
    private class Way(val places: Map<String, Placement>, val steps: List<CStep>, val elements: List<CElement>)

    /** the weight changes of two triple steps: the count as it is written, its beat within the four (`and`: on the
     *  swung "&" of that beat), whether it goes onto the foot that is free when the lead-in begins, and which of the
     *  two triple steps it belongs to */
    private class Shift(val count: String, val beat: Int, val and: Boolean, val onFree: Boolean, val triple: Int)
    private val shifts = listOf(Shift("3", 0, false, true, 0), Shift("3&", 0, true, false, 0), Shift("4", 1, false, true, 0),
                                Shift("5", 2, false, false, 1), Shift("5&", 2, true, true, 1), Shift("6", 3, false, false, 1))

    /** a swipe's part being approached: part `part` (called `name` on the screen) starts at clock beat `end`; until then
     *  the dancers dance `lead`, or, where there is none (see leadIn), the composition's own last beats before the part */
    private class Approach(val part: Int, val end: Double, val lead: LeadIn?, val name: String)
    private var approach: Approach? = null
    private val leads = HashMap<Pair<Int, Int>, LeadIn?>()   // made when first needed, by part and beats; null: the part cannot have one

    init {
        pb.onChange = { host.buttons() }
        pb.onFocusLoss = { pause() }
        pb.onMessage = { m -> host.message(m) }
        val p = piece
        swing = pb.swing() ?: Piece.SWING
        val composed = p?.compose(data, swing)
        if (p == null || composed == null || composed.errors.isNotEmpty()) {
            error = composed?.errors?.joinToString("\n") ?: Texts.NOTHING_TO_SHOW
        } else {
            val t = Timeline(composed, swing); tl = t
            stops = stopsOf(t)
            val ptl: Timeline = if (p.isComposition) t else chainedLoop(p, swing) ?: goesOn(p, swing) ?: t.also { period = t.length + LOOP_REST }
            playTl = ptl
            playStarts = ptl.composed.elements.map { it.start }.toDoubleArray()
            parts = (if (p.isComposition) composed.elements.filter { it.entryStart || it.annotation != null } else composed.elements)
                .map { it.start }.ifEmpty { composed.elements.map { it.start } }
            pb.boundaryAfter = { b -> boundaryAfter(b) }
            // a composition plays once, so the clock's beats are its own beats
            if (p.isComposition) cues = ptl.composed.elements.filter { said(it).isNotEmpty() }.map { Pair(it.start, it) }
            if (cues.isNotEmpty()) jumpLead = ANNOUNCE_LEAD
            if (p.isComposition) pb.prefetch(composed.elements.mapNotNull { announcement(it) }.distinct())
        }
    }

    /** the first picture, once the screen is there: the first step (the start position), playing at once for the daily
     *  exercise; otherwise standing there, the bars away as when it plays (user 2026-11-21: "I don't like the fact that
     *  you start a new dance with the bars open. I prefer the bars closed and a hint to swipe down to open them"; until
     *  then a piece that did not play at once opened with its bars shown) */
    fun open() {
        openedAt = host.nowMs()
        val t = tl; val p = piece
        if (error != null || t == null || p == null) {
            host.show(Scene(emptyMap(), emptyMap(), name, banner = error ?: Texts.NOTHING_TO_SHOW))
            return
        }
        host.strip(cellsOf(t, stops, Texts.START), callouts(p, t))
        host.buttons()
        show()
        if (autoplay) play()
        hints()
    }

    // ------------------------------------------------------------------ what the fronts pass on

    /** a swipe to the left (forward = true) or to the right */
    fun swipe(forward: Boolean) {
        if (playing) skip(forward) else step(if (forward) 1 else -1)
        learned(Hint.SWIPE_SIDE)   // the user has found it: no more hint for that
    }
    /** A swipe down or up on the floor, either of them: the bars come when they are away and go when they are shown
     *  (user 2026-11-21: "swiping up or down opens them and swiping up or down closes them"; until then a swipe down
     *  brought them and only a swipe up sent them away). Bringing them is one of the things the hints teach: the flag
     *  goes up, whichever way the swipe went. */
    fun swipeDown() = swipeUpOrDown()
    fun swipeUp() = swipeUpOrDown()
    private fun swipeUpOrDown() { if (barsShown) hideBars() else { justBrought = true; showBars(); learned(Hint.SWIPE_DOWN) } }

    /** a tap on the floor, passed on the moment the finger lifts: it pauses the dance when it plays, and plays it when
     *  it stands (user 2026-11-21). There is no double tap any more: every tap is one of these. */
    fun tap() {
        val was = playing
        playPause()
        if (playing != was) learned(if (was) Hint.TAP_PAUSE else Hint.TAP_PLAY)   // the tap did it: no more hint for that
    }
    fun playPause() { if (playing) pause() else play() }
    fun toggleMute() { pb.setMuted(!pb.muted); host.buttons() }
    /** the page went out of sight, or the app into the background */
    fun hidden() { if (playing) pause() }
    fun release() { released = true; travel = null; playing = false; pb.release(); hints() }

    // ------------------------------------------------------------------ the hints

    /** The one hint that fits what is on the screen, among those whose flag is still down (see Hint), in this order:
     *  - with the bars shown, first the swipe to the side on the floor (user 2026-11-22: "after I slide down, then
     *    there should be a hint to slide side to side on the dance floor itself"); then as below, the swipe down aside
     *    (the bars are there). Nothing for the bottom bar itself (v71 to v77 hinted at a tap on one of its steps and
     *    at its drag; the user, 2026-11-22: "there should be no bottom bar hints");
     *  - while the dance stands: the swipe down that brings the bars (user 2026-11-21: "the bars closed and a hint to
     *    swipe down to open them"; and, after a pause, a second later: user 2026-11-22: "After I pause, then I want
     *    ... the slide down hint to come immediately after that", then "like 1 second ... after"), then the swipe to
     *    the side that steps on and back (user 2026-11-22: "there needs to be slide side to side hint"), then the tap
     *    that plays;
     *  - while it plays: the tap that pauses, then the swipe down, then the swipe to the side (which goes to the next
     *    or the previous part). */
    private fun hintNow(): Hint? {
        if (released || error != null || tl == null) return null
        fun down(h: Hint) = !host.knows(h.key)
        val order = LinkedHashSet<Hint>()   // (a hint added twice keeps its first place)
        if (barsShown) order.add(Hint.SWIPE_SIDE)
        if (playing) order.addAll(listOf(Hint.TAP_PAUSE, Hint.SWIPE_DOWN, Hint.SWIPE_SIDE))
        else order.addAll(listOf(Hint.SWIPE_DOWN, Hint.SWIPE_SIDE, Hint.TAP_PLAY))
        if (barsShown) order.remove(Hint.SWIPE_DOWN)
        if (stops.size < 2) order.remove(Hint.SWIPE_SIDE)
        return order.firstOrNull { down(it) }
    }

    /** The user has put a finger on the screen (or pressed a key): the hint on the screen goes at once, and comes back
     *  only once the screen has been left alone for a while (HintPainter.delay): a hint never plays while the user is
     *  busy, and does not give up for good either (common practice for gesture hints, looked up on 2026-11-22: hints
     *  wait for the user to be idle and are cancelled by a touch). The screens call this at every touch, before the
     *  touch does anything else. */
    fun touched() { hint?.let { host.hint(it, HintPainter.firstAt(it, hintHold())) } }

    /** what is left of the first HintPainter.FIRST seconds after the floor opened, in seconds (user 2026-11-22: "make
     *  the first hint appear after 8 seconds of the start of the app"; 14 s until v78) */
    private fun hintHold(): Double =
        if (openedAt.isNaN()) HintPainter.FIRST else maxOf(0.0, HintPainter.FIRST - (host.nowMs() - openedAt) / 1000.0)

    /** tell the screen which hint to show, when that has changed, and when it first shows: its own wait; but a second
     *  after the user's own move for the two hints that follow one (user 2026-11-22: "like 1 second ... after"): the
     *  swipe down after a pause, and the swipe to the side after the swipe that brought the bars; also when it was the
     *  hint already (the touch that did the move had just started its wait again). None in the floor's first
     *  HintPainter.FIRST seconds (8), those two included (user 2026-11-22: "yes, they should also wait 14 seconds after
     *  the dance opens", when it was 14). */
    private fun hints() {
        val want = hintNow()
        val paused = justPaused; justPaused = false
        val brought = justBrought; justBrought = false
        val soon = when {
            want == Hint.SWIPE_DOWN && paused -> HintPainter.AFTER_PAUSE
            want == Hint.SWIPE_SIDE && brought -> HintPainter.AFTER_BARS
            else -> null
        }
        if (want != hint || soon != null) {
            hint = want
            host.hint(want, if (want == null) 0.0 else HintPainter.firstAt(want, hintHold(), soon ?: HintPainter.delay(want)))
        }
    }

    /** the user did it: the flag goes up for good, and the next hint (if any) takes its place */
    private fun learned(h: Hint) {
        if (!host.knows(h.key)) host.learned(h.key)
        hints()
    }

    val muted: Boolean get() = pb.muted
    val loading: Boolean get() = playing && pb.loading
    /** the tempo button's number */
    fun tempoLabel(): String = pb.bpm().roundToInt().toString()
    /** the song button's words: the song that plays, or would play first */
    fun songLabel(): String {
        val title = pb.currentTrack()?.title ?: ""
        return if (pb.song == MusicPlan.SHUFFLE) Texts.shuffleNow(title) else title
    }

    /** the tempo: the song's tempo variants, from 40 BPM slower to 20 BPM faster (the same offset for every song). A
     *  song that has only its own tempo (one that the listener added) has only that line. */
    fun tempoChoices(): List<Choice> {
        val t = pb.currentTrack() ?: return emptyList()
        val plays = t.variantFor(pb.bpmOffset).offset
        return MusicPlan.BPM_OFFSETS.filter { off -> t.variants.isEmpty() || t.variants.any { it.offset == off } }.map { off ->
            val bpm = t.variantFor(off).bpm.roundToInt()
            Choice(if (off == 0) Texts.bpmOriginal(bpm) else Texts.bpm(bpm), off == plays, off.toString())
        }
    }
    /** a line of tempoChoices() was picked */
    fun chooseTempo(key: String) { key.toIntOrNull()?.let { pb.setBpmOffset(it); host.buttons() } }

    /** the song menu (user 2026-11-21): first "Play all", which is what plays unless something else is chosen: the songs
     *  in the order they are stored, the first one first, round and round. Then each song by itself, in that order;
     *  where songs can be added, "Upload…"; and last "Shuffle play". Nothing says which song is the best: it is
     *  simply the first. */
    fun songChoices(): List<Choice> {
        val out = ArrayList<Choice>()
        val one = pb.tracks.any { it.key == pb.song }
        out.add(Choice(Texts.PLAY_ALL, !one && pb.song != MusicPlan.SHUFFLE, MusicPlan.ALL))
        for (t in pb.tracks) {
            val hint = t.difficulty.substringBefore(":").substringBefore(",").trim()
            val b = Texts.bpm(t.bpm.roundToInt())
            out.add(Choice(if (hint.isEmpty()) "${t.title} · $b" else "${t.title} · $b · $hint", pb.song == t.key, t.key))
        }
        if (pb.canAddSongs) out.add(Choice(Texts.UPLOAD, false, UPLOAD, checkable = false))
        out.add(Choice(Texts.SHUFFLE_PLAY, pb.song == MusicPlan.SHUFFLE, MusicPlan.SHUFFLE))
        return out
    }
    /** a line of songChoices() was picked */
    fun chooseSong(key: String) {
        if (key == UPLOAD) { host.addSong(); return }
        pb.chooseSong(key); host.buttons()
    }

    // ------------------------------------------------------------------ beats: the clock's, the playing timeline's, the piece's

    /** the length of one loop in clock beats; 0 for a composition, which plays once */
    private fun cycle(): Double = if (loopBeats > 0) loopBeats else period

    /** the clock beat at which the piece began, or would have begun, for the loop that clock beat b is in: 0 in the first one */
    private fun began(b: Double): Double { val c = cycle(); return if (c <= 0 || b < loopStart) 0.0 else floor((b - loopStart) / c) * c }

    /** the beat of playTl shown at clock beat b */
    private fun playBeat(b: Double): Double {
        val ptl = playTl ?: return b
        return when {
            b < 0 -> b
            loopBeats > 0 -> if (b < ptl.length) b else loopStart + (b - loopStart) % (ptl.length - loopStart)
            period > 0 -> { val m = b % period; if (m < ptl.length) m else m - period }
            else -> b
        }
    }

    /** the beat of the piece (danced once) at clock beat b; NaN in the triple steps that close a loop */
    private fun pieceBeat(b: Double): Double {
        val t = tl ?: return b
        if (b < 0 || cycle() <= 0) return b
        if (loopBeats > 0) { val x = b - began(b); return if (x < t.length) x else Double.NaN }
        return playBeat(b)
    }

    /** the clock beat of beat p of the piece, in the loop that clock beat `near` is in (the first when there is none) */
    private fun clockBeat(p: Double, near: Double): Double {
        if (cycle() <= 0 || near.isNaN() || near < 0 || (loopStart > 0 && p < loopStart)) return p   // (what comes before loopStart is only in the first)
        return began(near) + p
    }

    /** where a new track may start: the first element start at or after clock beat b; null after a composition's end */
    private fun boundaryAfter(b: Double): Double? {
        val ptl = playTl ?: return null
        val wrap = if (loopBeats > 0) ptl.length - loopStart else period
        if (wrap <= 0) return playStarts.firstOrNull { it >= b }
        val base = if (b < loopStart) 0.0 else floor((b - loopStart) / wrap) * wrap
        for (k in 0..1) for (s in playStarts) { val x = base + k * wrap + s; if (x >= b && (x == s || s >= loopStart)) return x }
        return null
    }

    /** the starts of the parts in clock beats, around clock beat b */
    private fun partsNear(b: Double): List<Double> {
        val c = cycle()
        if (c <= 0) return parts
        val base = began(b)
        return listOf(base - c, base, base + c).filter { it >= 0 }.flatMap { s -> (if (s > 0 && loopStart > 0) listOf(loopStart) else parts).map { s + it } }
    }

    /** the piece padded with triple steps until it closes, then chained to about CHAIN_BEATS: the loop that plays, so
     *  that the last beat flows into the first. Null when the piece does not close on itself. */
    private fun chainedLoop(p: Piece, swing: Double): Timeline? {
        val one = p.compose(data, swing, padToLoop = true)
        if (one.errors.isNotEmpty() || !one.closes) return null
        val names = one.elements.map { SeqItem(it.name, it.group, null, it.entryIndex, it.entryStart, it.entryLabel, it.endState, it.free) }   // the versions the first loop chose
        val n = (CHAIN_BEATS / one.length).toInt().coerceIn(2, 600)
        val chain = ArrayList<SeqItem>(); repeat(n) { chain.addAll(names) }
        val c = Composer.compose(data, chain, p.startState, swing, one.startFree)
        if (c.errors.isNotEmpty()) return null
        val m = one.elements.size
        val elements = c.elements.mapIndexed { k, e -> e.copy(filler = one.elements[k % m].filler) }
        val steps = c.steps.map { s -> s.copy(filler = elements[s.element].filler) }
        loopBeats = one.length
        return Timeline(Composed(steps, elements, c.start, c.startHands, c.startState, c.startFree, c.endState, c.endFree, c.length, c.errors), swing)
    }

    /** An element that does not close, but goes on as another version of itself, which does and which is the end of this one: the kick throughs, where only
     *  the first of a row has a touch step before it (user 2026-12-26: "there shouldn't be a touch step between every two kick throughs"). It is danced
     *  once and then that version over and over, counted as the end of the piece is: the loop goes back to `loopStart`, not to the beginning. */
    private fun goesOn(p: Piece, swing: Double): Timeline? {
        val one = p.compose(data, swing); val e = one.elements.singleOrNull() ?: return null
        if (one.errors.isNotEmpty() || one.closes) return null
        val on = data.candidates(e.name, e.endState, e.endFree).firstOrNull { it.endState == it.startState && it.endFree == it.free && it.beats < e.beats } ?: return null
        val chain = p.seq + List((CHAIN_BEATS / on.beats).toInt()) { SeqItem(on.name, null, null, 0, true, on.name, on.endState, on.free) }
        val c = Composer.compose(data, chain, p.startState, swing, one.startFree)
        if (c.errors.isNotEmpty()) return null
        val from = e.beats - on.beats
        fun danced(k: Int, t0: Int) = c.steps.filter { it.element == k && it.t > t0 - 1e-6 }.map { listOf(((it.t - t0) * 1e6).roundToInt(), it.dancer, it.foot, it.kind) }
        if (danced(0, from) != danced(1, e.beats)) return null
        fun counted(count: String) = (count.trimEnd('&').toInt() + from).toString() + (if (count.endsWith("&")) "&" else "")
        loopBeats = on.beats.toDouble(); loopStart = from.toDouble()
        return Timeline(Composed(c.steps.map { if (it.element == 0) it else it.copy(count = counted(it.count)) }, c.elements, c.start, c.startHands, c.startState, c.startFree, c.endState, c.endFree, c.length, c.errors), swing)
    }

    // ------------------------------------------------------------------ what the floor shows

    private fun weightsAt(t: Timeline, b: Double) = mapOf('L' to t.weights('L', b), 'F' to t.weights('F', b))
    private fun fillerColor(el: CElement?): Int? = if (el?.filler == true) Colors.FILLER else null

    private fun titleOf(el: CElement?, b: Double, counting: Boolean): String = when {
        b < 0 -> if (counting) Texts.READY else Texts.START_POSITION
        el == null -> ""
        el.filler -> el.name + Texts.FILLER_SUFFIX
        el.group != null -> el.name + "   (" + el.group + ")"
        else -> el.name
    }

    /** the instant a stop is shown at, and play starts from: the weight settled on what landed at b, but before anything
     *  lands next; one instant for the feet and the weights, so that the first frame of play is this very picture */
    private fun settled(t: Timeline, b: Double): Double {
        var next = Double.POSITIVE_INFINITY
        for (d in t.dancers.values) for (track in d.tracks.values) { val n = track.around(b + 1e-6).second; if (n != null && n.tLand > b + 1e-6) next = minOf(next, n.tLand) }
        return minOf(t.settledAfter(b), next - 1e-3)
    }

    /** a stop at rest: the feet and their weights at its settled instant, and a dashed arrow for every foot that
     *  landed at the stop, from where it was and along the path it took (both dancers at once); the floor adds a small
     *  round arrow beside a step that turns its foot by more than a quarter turn (FeetPainter.arrows) */
    private fun stopScene(t: Timeline, b: Double, banner: String?): Scene {
        val arrows = ArrayList<Arrow>()
        for (d in listOf('L', 'F')) for (f in listOf('L', 'R')) {
            val track = t.dancers[d]!!.tracks[f]!!
            val cur = track.around(b + 1e-6).first   // (a hair later: see Timeline.wordsAt)
            if (kotlin.math.abs(cur.tLand - b) < 1e-6) {
                val i = track.landings.indexOf(cur)
                if (i > 0) {
                    val prev = track.landings[i - 1].p
                    // a foot that moved, went round by the anchors of its path, or turned a lot on the spot
                    val moved = kotlin.math.abs(prev.x - cur.p.x) > 0.5 || kotlin.math.abs(prev.y - cur.p.y) > 0.5
                    if (moved || cur.via.isNotEmpty() || kotlin.math.abs(cur.p.h - prev.h) > FeetPainter.TURN_MARK) arrows.add(Arrow(d, prev, cur.p, cur.via))
                }
            }
        }
        val el = t.elementAt(b)
        val s = settled(t, b)
        return Scene(t.feetAt(s), weightsAt(t, s), titleOf(el, b, false), if (b < 0) "" else t.countLabel(b), arrows, banner, fillerColor(el),
            t.actsAt(s).mapValues { it.value.still() }, t.wordsAt(b))
    }

    /** any instant of the dance as it moves: while it plays, and while the feet travel to a stop; no arrows */
    private fun flowScene(t: Timeline, b: Double, banner: String?, counting: Boolean): Scene {
        val el = t.elementAt(b)
        // the ring of a tap only while the dance plays: a travel to a stop ends in a still picture, which would cut it off
        val acts = t.actsAt(b).let { a -> if (counting) a else a.mapValues { it.value.still() } }
        return Scene(t.feetAt(b), weightsAt(t, b), titleOf(el, b, counting), if (b < 0) "" else t.countLabel(b), emptyList(), banner, fillerColor(el), acts)
    }

    /** stop k as a beat of the clock: in the loop of the last pause (the first loop before any) */
    private fun stopBeat(k: Int): Double = clockBeat(stops[k], pausedClock)

    private fun setCurrent(k: Int) { stripCurrent = k; host.stripCurrent(k) }

    /** the stop we are on, drawn from the timeline that plays, in the loop of the last pause, so that play starts from
     *  exactly this picture */
    private fun show(banner: String? = null) {
        val ptl = playTl ?: return
        host.show(stopScene(ptl, playBeat(stopBeat(idx)), banner))
        setCurrent(idx)
        if (barsShown) host.stripScrollTo(idx, true)
    }

    /** an entry as the voice says it, with how often it repeats: "side to side x10" -> "side to side, 10 times" */
    private fun spokenEntry(label: String): String {
        val m = Regex("^(.*?)\\s*x(\\d+)$").matchEntire(label)
        return if (m != null) "${m.groupValues[1]}, ${m.groupValues[2]} times" else label
    }
    /** an element's annotation in a composition as the voice says it: its "say:" text, and the entry it starts */
    private fun said(e: CElement): List<String> = listOfNotNull(e.annotation, if (e.entryStart) spokenEntry(e.entryLabel) else null)
    /** the same as it is written, on the floor and in the bottom bar: without how many times, be it an entry's "x N" or a
     *  "say:" text that ends in ", N times" (user 2026-11-16: the voice says the number, the screen does not) */
    private fun phrases(e: CElement): List<String> = said(e).map { it.replace(TIMES, "") }
    private fun announcement(e: CElement): String? = said(e).joinToString(". ").ifEmpty { null }

    /** the bottom bar's annotations: a composition's "say:" texts and entry names; a building block's element names */
    private fun callouts(p: Piece, t: Timeline): List<Pair<Int, String>> = t.composed.elements.mapNotNull { e ->
        val text = when (p.kind) {
            Piece.COMPOSITION -> phrases(e).joinToString(" · ")
            Piece.BLOCK -> e.name
            else -> ""
        }
        if (text.isEmpty()) null else Pair(stopIndex(stops, e.start), text)
    }

    // ------------------------------------------------------------------ frames: the dance playing, the feet travelling

    private fun askFrame() {
        if (frameAsked || released) return
        frameAsked = true
        host.nextFrame { frameAsked = false; frame() }
    }

    private fun frame() {
        if (released) return
        val ptl = playTl ?: return
        if (playing) {
            val b = pb.beatNow()
            if (cycle() <= 0 && b >= ptl.length) { endOfPiece(); return }
            if (b >= hold) hold = Double.NEGATIVE_INFINITY
            approach?.let { if (b >= (it.lead?.until ?: it.end)) approach = null }   // the part has started
            announce(b)
            drawPlaying(if (b < hold) hold else b)
            askFrame()
            return
        }
        val tr = travel ?: return
        val u = ((host.nowMs() - tr.t0) / tr.ms).coerceIn(0.0, 1.0)
        if (u >= 1.0) { travel = null; host.show(stopScene(ptl, tr.stop, null)) }   // the feet are there: now the arrows
        else { host.show(flowScene(ptl, tr.from + (tr.to - tr.from) * u, null, false)); askFrame() }
    }

    // ------------------------------------------------------------------ stepping by hand

    /** one stop forward or back; past the last comes the first again, and before the first the last (user 2026-10-19).
     *  The one way of stepping (user 2026-11-17): the arrows of the stop we leave go, the feet travel from its settled
     *  state to the settled state of the next one, and only when they are there do that stop's arrows come (stopScene):
     *  where each foot that stepped came from, and by which path. Every travel takes STEP_BEATS of a beat, whatever the
     *  step, and plays that stretch of the dance at an even rate, so the feet speed up and slow down exactly as they do
     *  when the dance plays (Timeline: a foot eases out of its place and into its landing). A swipe back is the same
     *  travel backwards, to the picture of the stop before, with its own arrows. Going round the end is a cut. Another
     *  swipe, a tap on a step or play cut a travel short: they draw their own picture. */
    private fun step(dir: Int) {
        val ptl = playTl ?: return
        if (stops.size < 2) return
        var next = idx + dir
        val wrapped = next < 0 || next >= stops.size
        if (wrapped) next = if (next < 0) stops.size - 1 else 0
        travel = null
        if (loopStart > 0 && minOf(stops[idx], stops[next]) < loopStart) pausedClock = 0.0   // its beginning is only in the first round
        val from = playBeat(stopBeat(idx)); val to = playBeat(stopBeat(next)); idx = next
        if (wrapped) { show(); return }
        setCurrent(idx)
        if (barsShown) host.stripScrollTo(idx, true)
        val tFrom = settled(ptl, from); val tTo = settled(ptl, to)
        val ms = (STEP_BEATS * 60.0 / pb.bpm() * 1000.0).coerceIn(60.0, 600.0)   // the limits only guard against a tempo that makes no sense
        travel = Travel(tFrom, tTo, to, host.nowMs(), ms)
        host.show(flowScene(ptl, tFrom, null, false))   // the arrows of the stop we leave go at once
        askFrame()
    }

    /** a tap on a step in the bottom bar goes straight there: the stop at rest, with its arrows */
    fun tapStop(k: Int) {
        if (k !in stops.indices) return
        if (playing) startAt(k, pb.beatNow(), quiet = true)
        else { travel = null; idx = k; show() }
    }

    // ------------------------------------------------------------------ playing: everything made afresh from a step

    private fun play() {
        if (playing || tl == null) return
        if (cycle() <= 0 && idx >= stops.size - 1) idx = 0   // a composition at its end starts again
        startAt(idx, pausedClock, quiet = false)
    }

    /** play from stop k, in the loop of clock beat `near`, with nothing kept from before (user 2026-10-28): the music
     *  from that step's place in the plan, the dance from exactly the picture of the step, the weight settled on what
     *  landed there. From the start position (unmuted), a count-in of four beats of music first, the dancers waiting.
     *  quiet: a jump while playing, whose part is shown but not read aloud (so that the music does not dip). */
    private fun startAt(k: Int, near: Double, quiet: Boolean) {
        val ptl = playTl ?: return
        travel = null; approach = null
        val b = clockBeat(stops[k], near)
        val countIn = k == 0 && !pb.muted
        val from = if (countIn) b - (MusicPlan.COUNT_IN - Piece.LEAD_IN) else b + (settled(ptl, playBeat(b)) - playBeat(b))
        pb.play(from)
        if (!pb.playing) { standAt(from); return }   // the sound is busy (a call)
        playing = true
        hold = if (countIn) b else Double.NEGATIVE_INFINITY
        lastCue = cues.indexOfLast { it.first < b - 0.01 }   // an element starting on this step is announced, one under way is not
        silentUntil = if (quiet) b + 0.05 else Double.NEGATIVE_INFINITY
        banner = null
        hideBars(); host.buttons()
        hints()
        askFrame()
    }

    /** pause: everything that played is let go (players, clock, drums, voice); what stays is the step we are on */
    private fun pause() {
        if (!playing) return
        justPaused = true   // (hints() takes it, when standAt asks for the hint)
        val b = pb.beatNow()
        pb.stop()
        // in the rock triple triples before a part: they are not steps of the piece, so the dance stands at the part's start
        val lead = approach?.takeIf { it.lead != null && b < it.end }
        standAt(if (lead != null) lead.end else if (b < hold) hold else b)
    }

    /** not playing, standing on the stop at clock beat b (in the triple steps that close a loop: its start) */
    private fun standAt(b: Double) {
        playing = false; approach = null
        pausedClock = b
        val p = pieceBeat(b)
        idx = if (p.isNaN()) 0 else stopIndex(stops, p)
        banner = null
        show(); host.buttons()
        hints()
    }

    /** a composition danced to its end */
    private fun endOfPiece() {
        playing = false; approach = null; pb.stop(); pausedClock = Double.NaN
        idx = stops.size - 1
        show(Texts.DONE); host.buttons(); showBars()
        hints()
    }

    /** while playing: to the next part, or back to the start of this one (the previous one in its first seconds) */
    private fun skip(forward: Boolean) {
        val b = pb.beatNow()
        if (cycle() > 0 || host.leadBeats == 0) { skipStraight(forward, b); return }
        // a composition: its parts, one by one. While the dancers are still on their way into a part (the rock triple
        // triples before it), that part is the one we are in: forward goes to the one after it, back to the one before.
        val coming = approach?.takeIf { b < it.end }
        val cur = coming?.part ?: parts.indexOfLast { it <= b + 0.05 }
        val to = when {
            forward -> cur + 1
            coming != null -> cur - 1
            cur >= 0 && b - parts[cur] > BACK_REPLAY_SECONDS * pb.bpm() / 60.0 -> cur   // well into the part: its start again
            else -> cur - 1
        }
        if (to >= parts.size) return   // nothing after the last part
        jumpTo(to)
    }

    /** A swipe that goes straight to a part, as every swipe did before 2026-11-21: in an element or a building block,
     *  which loop (their parts are their elements); and in a composition when the settings say 0 beats in place. A
     *  composition's part is landed on ANNOUNCE_LEAD beats before it starts (`jumpLead`), in the
     *  composition's own last steps before it, where its annotation comes up: it is on the screen for those beats and
     *  gone when the part starts (user 2026-11-16), written and not read aloud. A part counts as the one we are in from
     *  the moment a swipe would land on it. */
    private fun skipStraight(forward: Boolean, b: Double) {
        val near = partsNear(b).map { it - jumpLead }   // where a swipe lands for each part
        val target = if (forward) (near.firstOrNull { it > b + 0.05 } ?: return) else {
            val cur = near.lastOrNull { it <= b + 0.05 } ?: 0.0
            if (b - cur > BACK_REPLAY_SECONDS * pb.bpm() / 60.0) cur else (near.lastOrNull { it < cur - 0.05 } ?: 0.0)
        }
        approach = null
        pb.play(target)   // from scratch, as any start
        if (!pb.playing) { standAt(target); return }   // the sound is busy (a call)
        hold = Double.NEGATIVE_INFINITY; banner = null
        lastCue = cues.indexOfLast { it.first < target - 0.01 }
        silentUntil = target + jumpLead + 0.05   // the part the swipe went to is written, not read aloud
    }

    /** Go to part `i` of the composition that plays (-1: its very beginning). The dancers get there by the part's
     *  lead-in (LeadIn): the clock, and the music with it, starts the settings' 2 or 4 beats before the part. A part with
     *  less than that before it (there is no dance before the beginning) is entered as before 2026-11-21: ANNOUNCE_LEAD
     *  beats before it, in the composition's own last steps before it. Either way the part's annotation is on the screen
     *  all the while (user 2026-12-26) and gone when the part starts (user 2026-11-16), and is not read aloud (2026-10-28:
     *  the music does not dip after a swipe). */
    private fun jumpTo(i: Int) {
        val start = if (i < 0) 0.0 else parts[i]
        val lead = if (i < 0) null else leadIn(i)
        val target = when { i < 0 -> 0.0; lead != null -> lead.from; else -> start - jumpLead }
        pb.play(target)   // from scratch, as any start
        if (!pb.playing) { standAt(if (lead != null) start else target); return }   // the sound is busy (a call)
        // what the part is called, for the title of its lead-in: the words of its annotation, as the bottom bar writes them
        val name = cues.firstOrNull { kotlin.math.abs(it.first - start) < 1e-6 }?.let { phrases(it.second).joinToString(" · ") } ?: ""
        approach = if (i < 0) null else Approach(i, start, lead, name)
        hold = Double.NEGATIVE_INFINITY; banner = null
        // the annotations of what the lead-in stands in for are not shown: the next one is the part's own
        lastCue = cues.indexOfLast { it.first < (if (lead != null) start else target) - 0.01 }
        silentUntil = (if (i < 0) jumpLead else start) + 0.05   // the part the swipe went to is written, not read aloud
    }

    /** the lead-in of part i, made when it is first needed; null when the part cannot have one */
    private fun leadIn(i: Int): LeadIn? = host.leadBeats.let { n -> leads.getOrPut(Pair(i, n)) { makeLeadIn(i, n) } }

    private fun makeLeadIn(i: Int, n: Int): LeadIn? {
        val main = playTl ?: return null
        val start = parts[i]
        val t0 = start - n
        if (t0 < -1e-6) return null   // the music has nothing before the beginning
        val k = main.composed.elements.indexOfFirst { kotlin.math.abs(it.start - start) < 1e-6 }
        if (k < 0) return null
        val e = main.composed.elements[k]
        // where every foot stands just before the part: the place it last landed on (a foot that is out in a touch or a
        // kick there, or left behind by half a turn: beside the other one, since it stands on it here)
        val at = LinkedHashMap<String, Placement>(); val acts = HashMap<String, Kind?>()
        for (d in listOf('L', 'F')) for (f in listOf('L', 'R')) main.dancers[d]!!.tracks[f]!!.around(start - 1e-6).first.let { at["$d.$f"] = it.p; acts["$d.$f"] = it.kind }
        val stand = Composer.stood(at, acts, if (k > 0) main.composed.elements[k - 1].endFree else e.free, data.states[e.startState]?.feet ?: emptyMap())
        // the foot that is free there: the one the dancer takes the first step of the part with
        val free = listOf('L', 'F').associateWith { d -> main.composed.steps.firstOrNull { it.dancer == d && it.t >= start - 1e-6 }?.foot ?: return null }
        val hands = main.handsAt(start - 1e-6)
        val way = if (n == 4 && Composer.FILLER in data.names) triplesInto(e, t0, stand, free, hands) else stepsInto(e, n, t0, stand, free, hands)
        // the part's first element behind it, as the composition has it. Its first move goes straight there: the way round the other foot (Element.leave)
        // starts where the element before left the foot
        val m = way.elements.size
        val steps = (way.steps + main.composed.steps.filter { it.element == k }.map { it.copy(element = m, via = it.via.drop(it.out)) }).sortedWith(compareBy({ it.t }, { it.dancer }))
        val composed = Composed(steps, way.elements + e, way.places, hands, e.startState, e.free, e.endState, e.endFree, start + e.beats, emptyList())
        val first = listOf('L', 'F').map { d -> steps.first { it.dancer == d && it.element == m } }
        // the camera has the places of the first steps in view as well, unless the dancers would be small then: two who kick away from each other
        val standing = way.places.values.toList(); val all = standing + first.map { Placement(it.x, it.y, it.heading) }
        return LeadIn(Timeline(composed, swing), t0, first.maxOf { it.t }, if (all.maxOf { it.y } - all.minOf { it.y } <= VIEW) all else standing)
    }

    /** two triple steps on the spot into the element e, from beat t0: the weight goes from leg to leg, no foot moves (see LeadIn) */
    private fun triplesInto(e: CElement, t0: Double, stand: Map<String, Placement>, free: Map<Char, Char>, hands: List<String>): Way {
        val steps = listOf('L', 'F').flatMap { d -> shifts.map { w ->
            val foot = if (w.onFree) free[d]!! else otherFoot(free[d]!!); val p = stand["$d.$foot"]!!
            CStep(t0 + w.beat + (if (w.and) swing else 0.0), w.count, d, foot, p.x, p.y, p.h, w.triple, hands, true)
        } }
        val other = e.free.other()
        fun triple(n: Int) = CElement(Composer.FILLER, t0 + 2.0 * n, 2, e.startState, e.startState, if (n == 0) e.free else other, if (n == 0) other else e.free, true, null, null, -1, false, Composer.FILLER)
        return Way(stand, steps, listOf(triple(0), triple(1)))
    }

    /** n steps in place into the element e, one on each of the n beats from t0, counted as dancers count somebody in: 7, 8, or 5, 6, 7, 8. Both stand as the
     *  position has them in which e begins, seen from the foot that carries the weight: the free one beside it, wherever the element before left it (after a
     *  Charleston figure it can lie behind the other one, or across it), and pointing the same way (hand to hand a foot with the weight is turned to the partner). */
    private fun stepsInto(e: CElement, n: Int, t0: Double, stand: Map<String, Placement>, free: Map<Char, Char>, hands: List<String>): Way {
        val position = data.states[e.startState]?.feet ?: emptyMap(); val places = HashMap(stand)
        for ((d, f) in free) {
            val on = stand["$d.${otherFoot(f)}"]!!; val a = position["$d.$f"] ?: continue; val b = position["$d.${otherFoot(f)}"] ?: continue
            val p = Frame(on.x, on.y, e.frame?.h ?: continue).apply(a.x - b.x, a.y - b.y, 0.0)
            places["$d.$f"] = Placement(p.x, p.y, on.h + 360 * kotlin.math.round((stand["$d.$f"]!!.h - on.h) / 360))   // (its own number of times round)
        }
        val steps = free.flatMap { (d, f) -> (0 until n).map { k ->
            val foot = if (k % 2 == 0) f else otherFoot(f); val p = places["$d.$foot"]!!
            CStep(t0 + k, (9 - n + k).toString(), d, foot, p.x, p.y, p.h, 0, hands, true)
        } }
        return Way(places, steps, listOf(CElement(Texts.STEP_IN_PLACE, t0, n, e.startState, e.startState, e.free, e.free, true, null, null, -1, false, Texts.STEP_IN_PLACE)))
    }

    /** the picture on the way into a part, at clock beat b: no step of the piece is framed below, and the title names the
     *  part from the first moment */
    private fun leadScene(a: Approach, lead: LeadIn, b: Double): Scene {
        return Scene(lead.tl.feetAt(b), weightsAt(lead.tl, b), Texts.leadIn((lead.tl.elementAt(b) ?: lead.tl.composed.elements[0]).name, a.name), lead.tl.countLabel(b), emptyList(), banner, Colors.FILLER, lead.tl.actsAt(b), clear = lead.view)
    }

    /** a composition's annotations, by the clock itself (so the first can come up during the count-in): each comes up
     *  ANNOUNCE_LEAD beats before its element starts, is read aloud, and goes away just as the element starts (user
     *  2026-11-16): once a part has started nothing is written. After a start or a jump, one whose time has already come
     *  comes up at once, for what is left until its element; with less than MIN_NOTICE beats left (play started on the
     *  part's first step) it is only read aloud. The part a jump went to is written, not read, and all through its
     *  lead-in (user 2026-12-26: "write the next element while the touch step is going on"). */
    private fun announce(b: Double) {
        val next = cues.getOrNull(lastCue + 1)
        if (next != null && b >= (approach?.takeIf { kotlin.math.abs(it.end - next.first) < 1e-6 }?.lead?.from ?: (next.first - ANNOUNCE_LEAD))) {
            lastCue++
            if (next.first - b >= MIN_NOTICE) { banner = phrases(next.second).joinToString("\n"); bannerUntil = next.first }
            if (next.first > silentUntil) announcement(next.second)?.let { pb.speak(it) }
        }
        if (b > bannerUntil) banner = null
    }

    private fun drawPlaying(b: Double) {
        val ptl = playTl ?: return
        val a = approach
        val lead = a?.lead
        if (a != null && lead != null && b < a.end) { host.show(leadScene(a, lead, b)); setCurrent(-1); return }
        val x = playBeat(b)
        host.show(flowScene(if (lead != null && b < lead.until) lead.tl else ptl, x, banner, true))
        val p = pieceBeat(b)
        val k = if (p.isNaN()) -1 else stopIndex(stops, p)
        setCurrent(k)
        if (barsShown && k >= 0) host.stripFollow(k)
    }

    // ------------------------------------------------------------------ the bars

    private fun showBars() {
        if (barsShown) return
        barsShown = true
        host.stripScrollTo(maxOf(stripCurrent, 0), false)
        host.bars(true)
        hints()
    }

    private fun hideBars() {
        if (!barsShown) return
        barsShown = false
        host.bars(false)
        hints()
    }
}
