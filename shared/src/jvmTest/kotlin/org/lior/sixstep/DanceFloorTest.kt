package org.lior.sixstep

import java.io.File
import kotlin.math.abs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** The dance floor's logic on the shipped daily exercise, with a screen and a sound made of nothing but a clock that the
 *  test moves: opening, stepping (the feet travel, then the arrows come), play, the annotations 2 beats ahead, a swipe
 *  to the next part and its lead-in of steps in place, a tap that plays and pauses, and the end of a piece. */
class DanceFloorTest {
    private val assets = File("../app/src/main/assets/dance")
    private val data = DanceData.parse(File(assets, "skeletons.json").readText())
    private val store = CompositionStore(File(assets, "compositions.json").readText())

    /** time, in ms: only the test moves it */
    private class Clock { var ms = 0.0 }

    private class Host(val clock: Clock) : FloorHost {
        var scene: Scene? = null
        var cells = 0
        var callouts: List<Pair<Int, String>> = emptyList()
        var current = -1
        var bars = false
        override var leadBeats = 2   // the settings' choice for the lead-in after a swipe: 0, 2 or 4 beats
        // the hints: what this user has done before (kept between floors, as a phone keeps it), and what the floor asks to be shown
        var known: HashSet<String>? = null   // null: a screen that keeps nothing, and so shows no hints
        var hint: Hint? = null
        val hints = ArrayList<Hint?>()       // every hint the floor asked for, in order
        val firsts = ArrayList<Double>()     // and with each, in how many seconds it was to show first
        override fun knows(what: String) = known?.contains(what) ?: true
        override fun learned(what: String) { known?.add(what) }
        override fun hint(hint: Hint?, first: Double) { this.hint = hint; hints.add(hint); firsts.add(first) }
        val banners = ArrayList<Pair<String, Double>>()   // every banner as it came up, with nothing else: filled by the test
        private val frames = ArrayList<() -> Unit>()
        override fun nowMs() = clock.ms
        override fun nextFrame(callback: () -> Unit) { frames.add(callback) }
        override fun show(scene: Scene) { this.scene = scene }
        override fun strip(cells: List<StepCell>, callouts: List<Pair<Int, String>>) { this.cells = cells.size; this.callouts = callouts }
        override fun stripCurrent(k: Int) { current = k }
        override fun stripScrollTo(k: Int, animate: Boolean) {}
        override fun stripFollow(k: Int) {}
        override fun bars(shown: Boolean) { bars = shown }
        override fun buttons() {}
        override fun message(text: String) {}
        /** one frame of the screen */
        fun frame() { val due = frames.toList(); frames.clear(); for (f in due) f() }
    }

    /** a steady tempo on the test's clock, no music */
    private class Player(val clock: Clock, val tempo: Double) : FloorPlayer {
        override var playing = false
        override val muted = false
        override val song = MusicPlan.ALL
        override val bpmOffset = 0
        override val tracks = emptyList<Track>()
        override val loading = false
        private var beat0 = 0.0
        private var ms0 = 0.0
        val spoken = ArrayList<Pair<String, Double>>()   // what was read aloud, and at which beat
        override fun beatNow() = if (playing) beat0 + (clock.ms - ms0) / 60000.0 * tempo else beat0
        override fun bpm() = tempo
        override fun currentTrack(): Track? = null
        override fun swing(): Double? = null
        var plays = 0   // how often the floor started the sound afresh (a swipe that goes nowhere does not)
        override fun play(b: Double) { plays++; playing = true; beat0 = b; ms0 = clock.ms }
        override fun stop() { beat0 = beatNow(); playing = false }
        override fun setMuted(m: Boolean) {}
        override fun chooseSong(key: String) {}
        override fun setBpmOffset(off: Int) {}
        override fun prefetch(texts: Collection<String>) {}
        override fun speak(text: String) { spoken.add(Pair(text, beatNow())) }
        override var boundaryAfter: (Double) -> Double? = { null }
        override var onChange: (() -> Unit)? = null
        override var onFocusLoss: (() -> Unit)? = null
        override var onMessage: ((String) -> Unit)? = null
        override fun readSettings() {}
        override fun release() {}
    }

    private class Rig(val clock: Clock, val host: Host, val player: Player, val floor: DanceFloor) {
        /** let `ms` pass, a frame every 10 ms; `each` sees the floor after every frame */
        fun run(ms: Double, each: (() -> Unit)? = null) {
            var left = ms
            while (left > 0) { clock.ms += 10.0; left -= 10.0; host.frame(); each?.invoke() }
        }
    }

    private fun rig(name: String, kind: String = Piece.COMPOSITION, autoplay: Boolean = false, tempo: Double = 120.0, known: HashSet<String>? = null,
                    data: DanceData = this.data, store: CompositionStore = this.store): Rig {
        val clock = Clock(); val host = Host(clock); val player = Player(clock, tempo)
        host.known = known
        val floor = DanceFloor(data, store, kind, name, 0, autoplay, player, host)
        assertNull(floor.error, "the floor cannot dance $name")
        floor.open()
        return Rig(clock, host, player, floor)
    }

    private val exercise: String get() = store.daily()!!.name

    /** user 2026-11-21: "I don't like the fact that you start a new dance with the bars open. I prefer the bars closed
     *  and a hint to swipe down to open them" */
    @Test fun itOpensOnTheStartPositionWithTheBarsAway() {
        val r = rig(exercise)
        assertEquals(Texts.START_POSITION, r.host.scene?.title)
        assertFalse(r.host.bars, "the bars are away, as when it plays")
        assertFalse(r.floor.barsShown)
        assertEquals(0, r.host.current)
        assertTrue(r.host.cells > 100, "a picture for every stop")
        assertTrue(r.host.callouts.any { it.second == "side to side" }, "the annotations are in the bottom bar, without their counts: ${r.host.callouts.take(3)}")
        assertFalse(r.floor.playing)
    }

    @Test fun aSwipeMakesTheFeetTravelAndThenTheArrowsCome() {
        val r = rig(exercise)
        r.floor.swipe(true)
        assertEquals(1, r.host.current, "the next stop is framed at once")
        assertTrue(r.floor.travelling)
        assertEquals(0, r.host.scene!!.arrows.size, "no arrows while the feet travel")
        r.run(80.0)
        assertTrue(r.floor.travelling, "still travelling after 80 ms (a third of a beat at 120 BPM is 167 ms)")
        assertEquals(0, r.host.scene!!.arrows.size)
        r.run(200.0)
        assertFalse(r.floor.travelling)
        assertTrue(r.host.scene!!.arrows.isNotEmpty(), "the arrows come once the feet are there (count 1: both step back)")
        assertEquals("1", r.host.scene!!.count)
        // every travel takes the same time, whatever the step: a whole beat, or the short second step of a triple
        for (k in 2..9) {
            r.floor.swipe(true)
            assertEquals(k, r.host.current)
            r.run(150.0); assertTrue(r.floor.travelling, "the travel to stop $k is still under way after 150 ms")
            assertEquals(0, r.host.scene!!.arrows.size)
            r.run(40.0); assertFalse(r.floor.travelling, "the travel to stop $k is over after 190 ms")
        }
        // back: the same travel backwards, to the stop before
        r.floor.swipe(false)
        assertEquals(8, r.host.current)
        r.run(150.0); assertTrue(r.floor.travelling)
        r.run(40.0); assertFalse(r.floor.travelling)
        // a swipe in the middle of a travel cuts it short and starts the next one
        r.floor.swipe(true); r.run(50.0); r.floor.swipe(true)
        assertEquals(10, r.host.current)
        r.run(150.0); assertTrue(r.floor.travelling)
        r.run(40.0); assertFalse(r.floor.travelling)
    }

    @Test fun playShowsEachAnnotationTwoBeatsAheadAndReadsItWithItsCount() {
        val r = rig(exercise)
        r.floor.playPause()
        assertTrue(r.floor.playing)
        assertFalse(r.host.bars, "the bars close when play starts")
        var up: Double? = null; var gone: Double? = null
        r.run(8000.0) {   // 8 s at 120 BPM: 16 beats from the count-in
            val b = r.player.beatNow(); val banner = r.host.scene?.banner
            if (banner == "side to side" && up == null) up = b
            if (up != null && gone == null && banner == null) gone = b
        }
        assertNotNull(up, "the annotation of the first part came up")
        assertTrue(abs(up!! - 4.0) < 0.1, "it came up 2 beats before the part (which starts on beat 6): at beat $up")
        assertTrue(abs(gone!! - 6.0) < 0.1, "it went as the part started: at beat $gone")
        assertEquals("side to side, 3 times", r.player.spoken.first().first, "the voice says how many times")
        assertTrue(abs(r.player.spoken.first().second - 4.0) < 0.1)
        assertEquals(0, r.host.scene!!.arrows.size, "no arrows while the dance plays")
    }

    /** user 2026-11-21: "the lead in is going to be just 2 triple steps ... completely in place. The legs don't need to
     *  move at all ... You just change the weight from one leg to the other ... It's more like a pause, and it's
     *  connected to the beat" */
    @Test fun aSwipeWhilePlayingLeadsInWithTwoTripleStepsOnTheSpot() {
        val r = rig(exercise); r.host.leadBeats = 4
        r.floor.playPause()
        r.run(5000.0)   // into "side to side" (beat 6 to 30)
        val spokenBefore = r.player.spoken.size
        r.floor.swipe(true)
        assertTrue(abs(r.player.beatNow() - 26.0) < 0.05, "the swipe lands 4 beats before the part at 30: ${r.player.beatNow()}")
        r.run(10.0)
        val stand = r.host.scene!!.feet   // where the dancers stand: where the part starts
        // four beats in which no foot moves and the weight goes from leg to leg; no step of the piece is framed
        val titles = ArrayList<String>(); val counts = ArrayList<String>()
        val weights = ArrayList<Triple<Double, Map<Char, Double>, Map<Char, Double>>>()   // (beat, his, hers)
        var bannerUp: Double? = null
        r.run(1890.0) {   // to beat 29.8
            val sc = r.host.scene!!; val b = r.player.beatNow()
            if (titles.lastOrNull() != sc.title) titles.add(sc.title)
            if (counts.lastOrNull() != sc.count) counts.add(sc.count)
            if (sc.banner != null && bannerUp == null) bannerUp = b
            weights.add(Triple(b, sc.weights['L']!!, sc.weights['F']!!))
            assertEquals(-1, r.host.current, "during the lead-in no step of the piece is the current one")
            assertEquals(0, sc.arrows.size)
            // until the foot of the part's first step leaves for it (0.7 of a beat before the part), nothing moves at all
            if (b < 29.25) for ((foot, p) in sc.feet) {
                val q = stand[foot]!!
                assertTrue(abs(p.x - q.x) < 1e-9 && abs(p.y - q.y) < 1e-9 && abs(p.h - q.h) < 1e-9, "at beat $b the foot $foot has moved: $p, it stood at $q")
            }
        }
        // named with the part it leads to, from the first moment on
        val triple = "triple step — lead-in to send out and bring back"
        assertEquals(triple, Texts.leadIn("triple step", "send out and bring back"))
        assertEquals("triple step — lead-in", Texts.leadIn("triple step", ""), "a part without a name: only that it is a lead-in")
        assertEquals(listOf(triple), titles, "two triple steps, nothing else")
        assertEquals(listOf("3", "3&", "4", "5", "5&", "6"), counts, "counted as two triple steps are")
        // the weight: he starts on his left (the foot the part starts with, free there), she on her right; each ends with that foot free again
        fun at(beat: Double) = weights.minByOrNull { abs(it.first - beat) }!!
        val his = listOf(26.45 to 'L', 26.92 to 'R', 27.5 to 'L', 28.5 to 'R', 28.92 to 'L', 29.5 to 'R')
        for ((beat, foot) in his) {
            val w = at(beat)
            val other = if (foot == 'L') 'R' else 'L'
            assertTrue(w.second[foot]!! > 0.8 && w.second[other]!! < 0.2, "at beat $beat his weight is on his $foot foot: ${w.second}")
            assertTrue(w.third[other]!! > 0.8 && w.third[foot]!! < 0.2, "at beat $beat her weight is on her $other foot: ${w.third}")
        }
        assertTrue(abs(bannerUp!! - 26.0) < 0.1, "the part's name is written all the while: from beat $bannerUp")
        assertEquals("send out and bring back", r.host.scene?.banner)
        // the part itself: the composition's own picture again, its name gone, its steps framed below
        r.run(200.0)
        assertFalse(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX), "at beat ${r.player.beatNow()} the part is danced: ${r.host.scene?.title}")
        assertNull(r.host.scene?.banner, "the name is gone once the part has started")
        assertTrue(r.host.current > 0)
        assertEquals(spokenBefore, r.player.spoken.size, "the part a swipe went to is not read aloud")
        // a tap pauses: the stop at rest, with its arrows
        r.floor.tap()
        assertFalse(r.floor.playing)
        assertTrue(r.host.current > 0)
    }

    @Test fun swipesDuringALeadInGoOnePartFurtherAndAPauseStandsAtThePart() {
        val r = rig(exercise); r.host.leadBeats = 4
        r.floor.playPause()
        r.run(5000.0)                       // in "side to side" (6 to 30)
        r.floor.swipe(true); r.run(500.0)   // on the way into "send out and bring back" (30)
        assertTrue(abs(r.player.beatNow() - 27.0) < 0.1)
        // forward again: the part after it, not the same one once more
        r.floor.swipe(true)
        val second = r.player.beatNow() + 4
        assertTrue(second > 31.0, "the next part starts at beat $second")
        r.run(500.0)
        // back, still on the way in: the part before (the one at 30), by its own lead-in
        r.floor.swipe(false)
        assertTrue(abs(r.player.beatNow() - 26.0) < 0.05, "back from a lead-in goes to the part before: ${r.player.beatNow()}")
        // and back again: "side to side" at beat 6
        r.run(300.0); r.floor.swipe(false)
        assertTrue(abs(r.player.beatNow() - 2.0) < 0.05, "a part 6 beats into the dance is entered from beat 2: ${r.player.beatNow()}")
        r.run(1000.0)
        assertTrue(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX))
        // and once more: the very beginning
        r.floor.swipe(false)
        assertTrue(abs(r.player.beatNow() - 0.0) < 0.05)
        r.run(500.0)
        assertFalse(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX), "the beginning is the piece itself: ${r.host.scene?.title}")
        // a pause in a lead-in: the dance stands on the first step of the part it was going to
        r.floor.swipe(true); r.run(1000.0)                     // towards "side to side" again
        assertTrue(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX))
        r.floor.tap()
        assertFalse(r.floor.playing)
        val stood = r.host.current
        assertTrue(r.host.scene!!.title.contains("side to side"), "paused in a lead-in, the dance stands on the part's first step: ${r.host.scene?.title}")
        assertEquals("3", r.host.scene?.count, "which is the first step of side to side's triple step")
        assertFalse(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX))
        // play from there: the part, announced as from any start
        val spoken = r.player.spoken.size
        r.floor.tap()
        assertTrue(r.floor.playing)
        r.run(300.0)
        assertTrue(r.host.current >= stood)
        assertTrue(r.player.spoken.size > spoken, "started on a part's first step by hand, its name is read")
        // a tap on a step of the bottom bar while it plays goes straight there, without a lead-in
        r.floor.tapStop(60); r.run(100.0)
        assertFalse(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX))
        assertTrue(r.host.current >= 60)
    }

    /** every part of every shipped composition, reached by swipes: the lead-in ends in the very picture the part
     *  starts with (no foot jumps when the composition's own steps take over) */
    @Test fun aLeadInFlowsIntoItsPartWithoutAJump() {
        for (c in store.compositions) for (beats in listOf(2, 4)) {
            val r = rig(c.name, tempo = 240.0); r.host.leadBeats = beats
            r.floor.playPause()
            fun tick() { r.clock.ms += 1.0; r.host.frame() }   // a frame every millisecond: 0.004 beats
            repeat(1500) { tick() }
            var parts = 0; var worst = 0.0; var worstAt = ""; var withLead = 0
            while (true) {
                val before = r.player.plays
                r.floor.swipe(true)
                if (r.player.plays == before) break   // no part after the last one
                parts++
                tick()
                if (!r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX)) { repeat(600) { tick() }; continue }   // a part without a lead-in
                withLead++
                var last = r.host.scene!!
                var guard = 0
                while (r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX) && guard++ < 20000) { last = r.host.scene!!; tick() }
                val first = r.host.scene!!
                for ((foot, p) in first.feet) {
                    val q = last.feet[foot]!!
                    val d = kotlin.math.hypot(p.x - q.x, p.y - q.y)
                    if (d > worst) { worst = d; worstAt = "${first.title}, foot $foot" }
                }
                repeat(300) { tick() }
            }
            println("lead-ins of $beats beats of \"${c.name}\": $parts parts, $withLead with a lead-in, the largest step of a foot where the piece takes over: ${"%.2f".format(worst)} cm ($worstAt)")
            assertTrue(parts > 0, "${c.name} has parts to swipe to")
            assertEquals(parts, withLead, "${c.name}: every part that a swipe goes forward to has four beats before it, and so a lead-in")
            assertTrue(worst < 1.0, "${c.name}: a foot jumps $worst cm where the lead-in hands over to $worstAt")
        }
    }

    /** user 2026-12-27: "make this a setting, 0, 2, or 4 beats for these fillers". Until then it was a switch, and who had switched it off keeps none */
    @Test fun theChoiceOfTheSettings() {
        assertEquals(listOf(0, 2, 4), DanceFloor.LEADS)
        assertEquals(2, DanceFloor.leadBeats(-1, true), "two beats until something is chosen"); assertEquals(0, DanceFloor.leadBeats(-1, false))
        for (n in DanceFloor.LEADS) for (was in listOf(true, false)) assertEquals(n, DanceFloor.leadBeats(n, was))
        assertEquals(2, DanceFloor.leadBeats(3, true), "nothing else can be chosen")
    }

    /** user 2026-12-27: "When skipping in compositions, instead of the filler between elements being basic step, make it just step in place over 2 beats." In
     *  every course; with the settings' 4 beats four steps where the dance has no triple steps */
    @Test fun aSwipeWhilePlayingLeadsInWithStepsInPlace() {
        val courses = Courses.parse(File(assets, "courses.json").readText())
        fun dance(course: Course, beats: Int): Rig {
            val data = DanceData.parse(File(assets.parentFile, course.skeletons).readText()); val store = CompositionStore(File(assets.parentFile, course.compositions).readText())
            return rig(store.daily()!!.name, data = data, store = store).also { it.host.leadBeats = beats; it.floor.playPause(); it.run(2500.0) }
        }
        for ((course, beats, name, start) in listOf(listOf("lindy", 2, "side to side", 6), listOf("charleston", 2, "kick the dog", 20), listOf("charleston", 4, "kick the dog", 20))) {
            val r = dance(courses.find(course as String), beats as Int); val spoken = r.player.spoken.size; val at = "$course, $beats beats"
            fun into(how: String) {
                assertTrue(abs(r.player.beatNow() - (start as Int - beats)) < 0.05, "$at, $how: $beats beats before the part at $start: ${r.player.beatNow()}")
                r.run(10.0); val stood = r.host.scene!!.feet; val counts = ArrayList<String>(); val his = ArrayList<Char>(); val hers = ArrayList<Char>()
                r.run(beats * 500.0 - 20) {
                    val sc = r.host.scene!!; val b = r.player.beatNow()
                    if (counts.lastOrNull() != sc.count) counts.add(sc.count)
                    assertEquals(Texts.leadIn("step in place", name as String), sc.title); assertEquals(name, sc.banner, "$at, $how, at beat $b: the next element is written all the while")
                    assertEquals(-1, r.host.current); assertTrue(sc.acts.isEmpty())
                    for ((list, d) in listOf(his to 'L', hers to 'F')) sc.weights[d]!!.entries.firstOrNull { it.value > 0.99 }?.let { if (list.lastOrNull() != it.key) list.add(it.key) }
                    // nothing moves, until the foot of the part's first step leaves for it
                    if (b < start - 0.75) for ((k, p) in sc.feet) { val q = stood[k]!!; assertTrue(abs(p.x - q.x) + abs(p.y - q.y) + abs(p.h - q.h) < 1e-9, "$at, $how, at beat $b: the foot $k moves") }
                }
                assertEquals(listOf("5", "6", "7", "8").takeLast(beats), counts, "$at, $how: counted in")
                // a step on every beat, first onto the foot with which the part begins (his left, her right), so that it is free again
                val steps = listOf('L', 'R', 'L', 'R').take(beats); assertEquals(steps, his, "$at, $how"); assertEquals(steps.map { otherFoot(it) }, hers, "$at, $how")
                r.run(100.0); assertNull(r.host.scene!!.banner, "$at, $how: the name goes as the part starts"); assertFalse(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX)); assertTrue(r.host.current > 0)
                assertEquals(spoken, r.player.spoken.size, "$at, $how: written, not read aloud")
            }
            r.floor.swipe(true); into("forward"); r.run(3000.0); r.floor.swipe(false); into("back to the start of the part")
        }
    }

    /** the settings' choice of 0 beats (until 2026-12-27 a switch; user 2026-11-21: "make this feature toggleable ... so that it's possible to
     *  disable it"): a swipe goes straight to the part, as every swipe did before the lead-in existed */
    @Test fun withNoBeatsInPlaceASwipeGoesStraightToThePart() {
        val r = rig(exercise)
        r.host.leadBeats = 0
        r.floor.playPause()
        r.run(5000.0)   // into "side to side" (beat 6 to 30)
        val spokenBefore = r.player.spoken.size
        r.floor.swipe(true)
        assertTrue(abs(r.player.beatNow() - 28.0) < 0.05, "the swipe lands 2 beats before the part at 30: ${r.player.beatNow()}")
        r.run(100.0)
        val sc = r.host.scene!!
        assertFalse(sc.title.contains(Texts.LEAD_IN_SUFFIX), "no rock triple triples: the composition's own last steps (${sc.title})")
        assertEquals("send out and bring back", sc.banner, "the part's name is up at once")
        assertTrue(r.host.current > 0, "a step of the piece is framed below")
        r.run(1100.0)   // past beat 30
        assertNull(r.host.scene?.banner, "the name is gone once the part has started")
        assertTrue(r.host.scene!!.title.startsWith("send out"), "the part is danced: ${r.host.scene?.title}")
        assertEquals(spokenBefore, r.player.spoken.size, "the part a swipe went to is written, not read aloud")
        // back, in the part's first seconds: the part before, again 2 beats ahead of it
        r.floor.swipe(false)
        assertTrue(abs(r.player.beatNow() - 4.0) < 0.05, "back in a part's first seconds goes to the part before: ${r.player.beatNow()}")
        // forward twice in a row: a part each time
        r.floor.swipe(true)
        assertTrue(abs(r.player.beatNow() - 28.0) < 0.05, "forward: ${r.player.beatNow()}")
        r.floor.swipe(true)
        assertTrue(abs(r.player.beatNow() - 64.0) < 0.05, "and forward again, to the part at 66: ${r.player.beatNow()}")
        r.run(100.0)
        assertFalse(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX))
        // well into a part, back goes to its own start
        r.run(4000.0)   // beat 72.2: more than 2 s after the swipe landed
        r.floor.swipe(false)
        assertTrue(abs(r.player.beatNow() - 64.0) < 0.05, "back, well into the part: its own start again: ${r.player.beatNow()}")
        // with another choice the next swipe leads in
        r.run(2000.0)   // into the part
        r.host.leadBeats = 4
        r.floor.swipe(true)
        assertTrue(abs(r.player.beatNow() - 158.0) < 0.05, "a swipe lands 4 beats before the part at 162: ${r.player.beatNow()}")
        r.run(50.0)
        assertTrue(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX), "and the dancers lead in: ${r.host.scene?.title}")
    }

    /** user 2026-11-21: "a series of flags ... that indicate what the user has already done. And once a user has already
     *  used some functionality, then we don't need to hint at it anymore. If the user didn't use some functionality,
     *  then we keep hinting at this functionality to the user until they use this functionality." */
    @Test fun aNewUserIsShownOneHintAtATimeUntilEachThingHasBeenDone() {
        val known = HashSet<String>()   // a new user: nothing done yet
        val r = rig(exercise, autoplay = true, known = known)
        // the daily exercise plays, the bars are away: a tap would pause it
        assertTrue(r.floor.playing && !r.floor.barsShown)
        assertEquals(Hint.TAP_PAUSE, r.host.hint)
        r.run(4000.0)
        assertEquals(Hint.TAP_PAUSE, r.host.hint, "it stays for as long as the dance plays and the tap has not been used")
        assertTrue(known.isEmpty())
        // paused with the play button of the top bar (the bars are away, so only a test can): that is not the tap, but it
        // is a pause, and a second after a pause comes the swipe down (user 2026-11-22), but not in the floor's first 8 s
        r.floor.playPause()
        assertEquals(Hint.SWIPE_DOWN, r.host.hint, "standing: first the swipe down")
        assertEquals(4.0, r.host.firsts.last(), 1e-6, "4 s into the floor: in 4 s, when its first 8 s are over")
        r.floor.playPause()
        assertTrue(known.isEmpty(), "pausing and playing another way raises no flag")
        assertEquals(Hint.TAP_PAUSE, r.host.hint)
        // the tap: the flag goes up; standing, the swipe down, a second later
        r.floor.tap()
        assertFalse(r.floor.playing)
        assertEquals(setOf("tap_pause"), known)
        assertEquals(Hint.SWIPE_DOWN, r.host.hint)
        assertEquals(4.0, r.host.firsts.last(), 1e-6)
        r.run(12000.0)   // 16 s into the floor: its first 8 s are over
        r.floor.touched(); r.floor.swipeDown()
        assertTrue(r.floor.barsShown)
        assertEquals(setOf("tap_pause", "bars"), known)
        // the bars are there: first the swipe to the side on the floor, a second later (user 2026-11-22: "after I
        // slide down, then there should be a hint to slide side to side on the dance floor itself")
        assertEquals(Hint.SWIPE_SIDE, r.host.hint)
        assertEquals(HintPainter.AFTER_BARS, r.host.firsts.last(), 1e-9, "a second later")
        // (a second swipe sends the bars away again: standing, the swipe to the side is still the hint, in its own
        // time; the next swipe brings the bars back, and the hint a second later again)
        r.floor.swipeDown(); assertFalse(r.floor.barsShown); assertEquals(Hint.SWIPE_SIDE, r.host.hint)
        r.floor.swipeUp(); assertTrue(r.floor.barsShown); assertEquals(Hint.SWIPE_SIDE, r.host.hint)
        assertEquals(HintPainter.AFTER_BARS, r.host.firsts.last(), 1e-9)
        // the bottom bar has no hints (user 2026-11-22: "there should be no bottom bar hints"): a tap on one of its steps
        // goes there and raises no flag
        r.floor.tapStop(7)
        assertEquals(7, r.host.current)
        assertEquals(setOf("tap_pause", "bars"), known)
        assertEquals(Hint.SWIPE_SIDE, r.host.hint)
        r.floor.swipe(true)
        assertEquals(8, r.host.current, "a step on")
        assertTrue("swipe_side" in known)
        // and last, the tap that plays
        assertEquals(Hint.TAP_PLAY, r.host.hint)
        r.floor.tap()
        assertTrue(r.floor.playing)
        assertEquals(setOf("tap_pause", "bars", "swipe_side", "tap_play"), known)
        assertEquals(Hint.values().map { it.key }.toSet(), known.toSet(), "every hint there is")
        assertNull(r.host.hint, "everything has been done: no hint is left")
        // and none comes back, whatever happens on the floor
        val asked = r.host.hints.size
        r.floor.tap(); r.run(500.0); r.floor.tap(); r.floor.swipeDown(); r.floor.swipeUp(); r.floor.tap(); r.floor.swipe(true); r.run(500.0)
        assertEquals(asked, r.host.hints.size, "the floor asks for no hint any more")
        // nor on another floor, on another day: the flags are the screen's, kept for good
        val again = rig(exercise, autoplay = true, known = known)
        again.run(4000.0); again.floor.tap(); again.floor.swipeDown()
        assertTrue(again.host.hints.all { it == null }, "a user who has done it all is shown nothing: ${again.host.hints}")
        // one hint at a time, each replaced by the next (the first two came twice: once for the top bar's button, which
        // paused and played without teaching the tap, and once for the tap itself; the swipe to the side stayed while
        // the bars went and came)
        assertEquals(listOf(Hint.TAP_PAUSE, Hint.SWIPE_DOWN, Hint.TAP_PAUSE, Hint.SWIPE_DOWN, Hint.SWIPE_SIDE, Hint.TAP_PLAY, null),
            r.host.hints.take(asked).filterIndexed { i, h -> i == 0 || r.host.hints[i - 1] != h })
    }

    /** user 2026-11-22: "After I pause, then I want the hint, the slide down hint to come immediately after that", and
     *  then "like 1 second ... after"; but not in the floor's first 8 s ("yes, they should also wait 14 seconds after
     *  the dance opens", when it was 14; then "make the first hint appear after 8 seconds"); a touch afterwards makes it
     *  wait for idleness as any hint */
    @Test fun aSecondAfterAPauseTheSwipeDownHintComes() {
        assertEquals(1.0, HintPainter.AFTER_PAUSE, 1e-9)
        val r = rig(exercise, autoplay = true, known = HashSet())
        r.run(2000.0)
        r.floor.tap()
        assertFalse(r.floor.playing)
        assertEquals(Hint.SWIPE_DOWN, r.host.hint)
        assertEquals(6.0, r.host.firsts.last(), 1e-6, "2 s into the floor: when its first 8 s are over")
        r.run(1000.0); r.floor.touched()
        assertEquals(Hint.SWIPE_DOWN, r.host.hint)
        assertEquals(5.0, r.host.firsts.last(), 1e-6, "after a touch it waits as any hint: here for the rest of the first 8 s")
        // one who knows the tap that pauses already: while it plays the hint is the swipe down; after a pause it comes
        // a second later all the same (the screens call touched() first, which starts its wait again; then the pause)
        val again = rig(exercise, autoplay = true, known = hashSetOf("tap_pause"))
        again.run(20000.0)
        assertTrue(again.floor.playing)
        assertEquals(Hint.SWIPE_DOWN, again.host.hint)
        again.floor.touched()
        assertEquals(HintPainter.delay(Hint.SWIPE_DOWN), again.host.firsts.last(), 1e-9)
        again.floor.tap()
        assertFalse(again.floor.playing)
        assertEquals(Hint.SWIPE_DOWN, again.host.hint)
        assertEquals(HintPainter.AFTER_PAUSE, again.host.firsts.last(), 1e-9, "after the pause: a second later")
        // and a tap that plays again: it waits as any hint
        again.run(2000.0); again.floor.touched(); again.floor.tap()
        assertTrue(again.floor.playing)
        assertEquals(HintPainter.delay(Hint.SWIPE_DOWN), again.host.firsts.last(), 1e-9)
        // a piece opened standing: the swipe down is its first hint too, but not a second later: in 8 s
        val opened = rig("side to side", kind = Piece.BLOCK, known = HashSet())
        assertEquals(Hint.SWIPE_DOWN, opened.host.hint)
        assertEquals(8.0, opened.host.firsts.last(), 1e-9)
        // a sideways swipe on the floor steps on and raises its flag, while it plays too (it goes to the next part)
        val k = HashSet<String>()
        val p = rig(exercise, autoplay = true, known = k)
        p.run(5000.0); p.floor.swipe(true)
        assertTrue(p.floor.playing && "swipe_side" in k)
    }

    /** user 2026-11-22: "after I slide down, then there should be a hint to slide side to side on the dance floor
     *  itself. Again, pretty much immediately, like with a lag of 1 second": a second after the swipe that brought the
     *  bars, standing or playing, but not in the floor's first 8 s ("yes, they should also wait 14 seconds after the
     *  dance opens", when it was 14); after a swipe that sent them away it waits as any hint */
    @Test fun aSecondAfterTheSwipeDownTheSwipeToTheSideIsHinted() {
        assertEquals(1.0, HintPainter.AFTER_BARS, 1e-9)
        // a piece just opened, standing: 2 s in, a swipe down; the swipe to the side when the first 8 s are over
        val r = rig("side to side", kind = Piece.BLOCK, known = HashSet())
        r.run(2000.0); r.floor.touched(); r.floor.swipeDown()
        assertTrue(r.floor.barsShown)
        assertEquals(Hint.SWIPE_SIDE, r.host.hint)
        assertEquals(6.0, r.host.firsts.last(), 1e-6, "2 s into the floor: in 6 s")
        // 20 s in, the bars sent away and brought back: a second later
        r.run(18000.0); r.floor.touched(); r.floor.swipeUp(); r.floor.touched(); r.floor.swipeDown()
        assertEquals(Hint.SWIPE_SIDE, r.host.hint)
        assertEquals(HintPainter.AFTER_BARS, r.host.firsts.last(), 1e-9, "after the first 8 s: a second later")
        // while the dance plays (the swipe down known already, and the tap that pauses): the swipe to the side was the
        // hint before the bars came; the swipe that brings them makes it come a second later
        val known = hashSetOf("tap_pause", "bars")
        val p = rig(exercise, autoplay = true, known = known)
        p.run(20000.0)
        assertTrue(p.floor.playing)
        assertEquals(Hint.SWIPE_SIDE, p.host.hint)
        p.floor.touched(); p.floor.swipeDown()
        assertTrue(p.floor.playing && p.floor.barsShown)
        assertEquals(Hint.SWIPE_SIDE, p.host.hint)
        assertEquals(HintPainter.AFTER_BARS, p.host.firsts.last(), 1e-9)
        // the bars sent away: in its own time (the touch started its wait again)
        p.run(3000.0); p.floor.touched(); p.floor.swipeUp()
        assertFalse(p.floor.barsShown)
        assertEquals(Hint.SWIPE_SIDE, p.host.hint)
        assertEquals(HintPainter.delay(Hint.SWIPE_SIDE), p.host.firsts.last(), 1e-9)
        // one who knows the swipe to the side: with the bars, the tap that plays, in its own time (nothing for the bottom
        // bar: user 2026-11-22, "there should be no bottom bar hints")
        val q = rig("side to side", kind = Piece.BLOCK, known = hashSetOf("swipe_side"))
        q.run(20000.0); q.floor.touched(); q.floor.swipeDown()
        assertEquals(Hint.TAP_PLAY, q.host.hint)
        assertEquals(HintPainter.delay(Hint.TAP_PLAY), q.host.firsts.last(), 1e-9)
    }

    /** opened from the explore page a piece stands on its first step, the bars away: the first hint there is the swipe
     *  down (the user's wish); the tap that plays follows once the bars have been found */
    @Test fun aPieceThatHasJustBeenOpenedHintsAtTheSwipeDownFirst() {
        val known = HashSet<String>()
        val r = rig("side to side", kind = Piece.BLOCK, known = known)
        assertTrue(!r.floor.barsShown && !r.floor.playing)
        assertEquals(Hint.SWIPE_DOWN, r.host.hint, "just opened and standing: first the way to the bars")
        r.floor.swipeDown()
        assertTrue(r.floor.barsShown)
        assertEquals(setOf("bars"), known)
        // the bars are there: the swipe to the side on the floor (and nothing for the bottom bar: user 2026-11-22,
        // "there should be no bottom bar hints")
        assertEquals(Hint.SWIPE_SIDE, r.host.hint)
        r.floor.tapStop(2)
        assertEquals(Hint.SWIPE_SIDE, r.host.hint, "a tap on a step changes no hint")
        assertEquals(setOf("bars"), known, "and raises no flag")
        r.floor.swipe(true)
        assertTrue("swipe_side" in known)
        // then the tap that plays, on the floor between the bars
        assertEquals(Hint.TAP_PLAY, r.host.hint)
        r.floor.tap()
        assertTrue(r.floor.playing && !r.floor.barsShown, "the tap plays, and the bars go")
        assertEquals(Hint.TAP_PAUSE, r.host.hint)
        r.floor.tap()
        assertEquals(setOf("bars", "swipe_side", "tap_play", "tap_pause"), known)
        assertNull(r.host.hint, "everything has been done")
        // someone who finds the tap first: the dance plays, and then the hint is the tap that pauses, not the swipe
        val k2 = HashSet<String>()
        val r2 = rig("side to side", kind = Piece.BLOCK, known = k2)
        assertEquals(Hint.SWIPE_DOWN, r2.host.hint)
        r2.floor.tap()
        assertTrue(r2.floor.playing)
        assertEquals(setOf("tap_play"), k2)
        assertEquals(Hint.TAP_PAUSE, r2.host.hint, "while it plays: the tap that pauses")
        r2.floor.tap()
        assertEquals(Hint.SWIPE_DOWN, r2.host.hint, "both taps known; paused: the swipe down")
        assertEquals(8.0, r2.host.firsts.last(), 1e-6, "a second later, but not in the floor's first 8 s")
        // and someone who only watched: paused with the top bar's button after playing, the first hint is the tap that plays
        val k3 = HashSet<String>()
        val r3 = rig(exercise, autoplay = true, known = k3)
        assertEquals(Hint.TAP_PAUSE, r3.host.hint)
        r3.floor.playPause()
        assertEquals(Hint.SWIPE_DOWN, r3.host.hint, "after a pause: the swipe down, a second later")
        assertTrue(HintPainter.delay(Hint.TAP_PLAY) >= 3.0, "the tap that plays, when it comes, waits a few seconds")
        // leaving the floor takes the hint away
        r3.floor.release()
        assertNull(r3.host.hint)
    }

    /** a hint never plays while the user is busy: every touch restarts its clock (the screen is told the same hint
     *  again), and with no hint on the screen a touch tells it nothing */
    @Test fun aTouchRestartsTheHintsClock() {
        val r = rig(exercise, autoplay = true, known = HashSet())
        assertEquals(Hint.TAP_PAUSE, r.host.hint)
        val before = r.host.hints.size
        r.floor.touched()
        assertEquals(before + 1, r.host.hints.size, "the screen is told again")
        assertEquals(Hint.TAP_PAUSE, r.host.hints.last(), "the same hint, its clock started afresh")
        val done = rig(exercise, autoplay = true, known = Hint.values().map { it.key }.toHashSet())
        val n = done.host.hints.size
        done.floor.touched()
        assertEquals(n, done.host.hints.size, "no hint, nothing to tell")
    }

    /** user 2026-11-22: "make the first hint appear after 8 seconds of the start of the app" (14 s until v78): the floor
     *  tells the screen how much of the first 8 seconds is left, with every hint and every touch */
    @Test fun noHintInTheFirst8SecondsAfterTheFloorOpens() {
        assertEquals(8.0, HintPainter.FIRST, 1e-9)
        val r = rig(exercise, autoplay = true, known = HashSet())
        assertEquals(Hint.TAP_PAUSE, r.host.hint)
        assertEquals(8.0, r.host.firsts.last(), 1e-9, "as it opens: in 8 s")
        r.run(2000.0); r.floor.touched()
        assertEquals(6.0, r.host.firsts.last(), 1e-6, "touched 2 s later: in 6 s")
        r.run(2000.0); r.floor.touched(); r.floor.swipeDown()
        assertTrue(r.floor.playing && r.floor.barsShown)
        assertEquals(Hint.SWIPE_SIDE, r.host.hint, "the bars brought 4 s in: the swipe to the side")
        assertEquals(4.0, r.host.firsts.last(), 1e-6, "not a second later, 4 s in: in 4 s (user 2026-11-22: 'they should also wait ... after the dance opens')")
        r.run(5000.0); r.floor.touched()
        assertEquals(HintPainter.delay(Hint.SWIPE_SIDE), r.host.firsts.last(), 1e-9, "after 8 s: the hint's own wait")
    }

    /** a screen that keeps no flags (the default) shows no hints at all */
    @Test fun aScreenThatKeepsNothingShowsNoHints() {
        val r = rig(exercise, autoplay = true)
        r.run(3000.0); r.floor.tap(); r.floor.swipeDown(); r.floor.tapStop(3)
        assertTrue(r.host.hints.all { it == null }, "${r.host.hints}")
    }

    /** user 2026-11-21: "swiping down when the bars are up ... should also close them. Like swiping up or down opens
     *  them and swiping up or down closes them" */
    @Test fun aSwipeUpOrDownBringsTheBarsAndASwipeUpOrDownSendsThemAway() {
        for (first in listOf(true, false)) for (second in listOf(true, false)) {
            val known = HashSet<String>()
            val r = rig(exercise, known = known)
            fun swipe(down: Boolean) { if (down) r.floor.swipeDown() else r.floor.swipeUp() }
            fun way(down: Boolean) = if (down) "down" else "up"
            assertFalse(r.host.bars)
            swipe(first)
            assertTrue(r.host.bars && r.floor.barsShown, "a swipe ${way(first)} brings the bars")
            assertEquals(setOf("bars"), known, "and the user has found them, whichever way the swipe went")
            swipe(second)
            assertFalse(r.host.bars || r.floor.barsShown, "a swipe ${way(second)} sends them away")
            swipe(!second)
            assertTrue(r.host.bars, "and a swipe ${way(!second)} brings them again")
            // the same while the dance plays
            r.floor.tap()
            assertTrue(r.floor.playing && !r.host.bars, "playing closes the bars")
            r.run(1500.0)
            swipe(second); assertTrue(r.host.bars, "while it plays: a swipe ${way(second)} brings the bars")
            swipe(first); assertFalse(r.host.bars, "and a swipe ${way(first)} sends them away")
            assertTrue(r.floor.playing, "the dance plays on")
        }
    }

    @Test fun aTapPlaysAndATapPauses() {
        val r = rig(exercise)
        assertFalse(r.host.bars, "opened standing, the bars away")
        r.floor.swipeDown()
        assertTrue(r.host.bars, "a swipe down brings them")
        r.floor.tap()
        assertTrue(r.floor.playing, "a tap starts the dance")
        assertFalse(r.host.bars, "and play closes the bars")
        r.run(3000.0)
        r.floor.tap()
        assertFalse(r.floor.playing, "a tap pauses, at once")
        r.run(150.0)
        r.floor.tap()
        assertTrue(r.floor.playing, "and the next tap, however soon, continues the dance: there is no double tap")
        // the bars brought up while it plays: a tap still pauses; a swipe up closes them
        r.run(1000.0)
        r.floor.swipeDown()
        assertTrue(r.host.bars)
        r.floor.tap()
        assertFalse(r.floor.playing)
        assertTrue(r.host.bars, "a tap does not close the bars")
        r.floor.swipeUp()
        assertFalse(r.host.bars, "a swipe does")
    }

    @Test fun theSongMenuHasPlayAllFirstAndShufflePlayLast() {
        val r = rig(exercise)
        val menu = r.floor.songChoices()
        assertEquals(Texts.PLAY_ALL, menu.first().label)
        assertTrue(menu.first().checked, "Play all is what is chosen until something else is")
        assertEquals(Texts.SHUFFLE_PLAY, menu.last().label)
        assertFalse(menu.last().checked)
        assertFalse(menu.any { it.key == DanceFloor.UPLOAD }, "no Upload line where songs cannot be added")
    }

    @Test fun aCompositionPlaysToItsEndAndSaysDone() {
        val r = rig(CompositionStore.QUICK_RECAP, tempo = 600.0)   // very fast, so that the test is short
        r.floor.playPause()
        r.run(20000.0)
        assertFalse(r.floor.playing, "it stopped at its end")
        assertEquals(Texts.DONE, r.host.scene?.banner)
        assertTrue(r.host.bars, "the bars come back")
        assertEquals(r.host.cells - 1, r.host.current, "on the last stop")
    }

    @Test fun anElementLoops() {
        val name = data.names.first { it.equals("tak turn", ignoreCase = true) }
        val r = rig(name, kind = Piece.ELEMENT, tempo = 240.0)
        r.floor.playPause()
        r.run(15000.0)   // 60 beats: ten times round a six-beat element
        assertTrue(r.floor.playing, "an element goes on until it is paused")
        assertTrue(r.player.beatNow() > 50)
    }

    // ------------------------------------------------------------------ touches and kicks (the Charleston, 2026-12-24)

    /** made-up elements with touches and kicks (dance/editor/test/make_acts_ref.py) */
    private val made = DanceData.parse(File("../dance/editor/test/acts_ref.json").readText())
    private fun dance(vararg entries: String) = CompositionStore("""{"compositions": [{"name": "it", "start_state": "side", "elements": [${entries.joinToString { "\"$it\"" }}]}], "sub_compositions": []}""")

    @Test fun aStopSaysWhenAFootKicksInsteadOfStepping() {
        val r = rig("it", data = made, store = dance("test kicks"))
        repeat(3) { r.floor.swipe(true); r.run(300.0) }
        var sc = r.host.scene!!
        assertEquals("3", sc.count)
        assertEquals(listOf(Pair(Texts.KICK, Colors.INK)), sc.doing(), "both kick on 3: one word under the count")
        assertEquals(setOf("L.L", "F.R"), sc.acts.keys, "his left and her right are up")
        assertTrue(sc.acts.values.all { it.kind == Kind.KICK && it.lift > 0.99 && it.ring == null })
        assertEquals(2, sc.arrows.size, "an arrow for each foot that swung out")
        assertTrue(sc.weights['L']!!['R']!! > 0.99 && sc.weights['F']!!['L']!! > 0.99, "the weight stays on the other foot: ${sc.weights}")
        r.floor.swipe(true); r.run(300.0); sc = r.host.scene!!
        assertEquals("4", sc.count)
        assertTrue(sc.doing().isEmpty() && sc.acts.isEmpty(), "on 4 the same feet step: ${sc.acts}")
        assertTrue(sc.weights['L']!!['L']!! > 0.99, "and take the weight")
    }

    @Test fun aTapShowsItsRingOnlyWhileTheDancePlays() {
        val r = rig("it", data = made, store = dance("test touches"))
        repeat(2) {
            r.floor.swipe(true)
            r.run(300.0) { assertTrue(r.host.scene!!.acts.values.all { a -> a.ring == null }, "no ring while the feet travel to a stop") }
        }
        assertEquals(listOf(Pair(Texts.TOUCH, Colors.INK)), r.host.scene!!.doing())
        r.floor.swipe(false); r.run(300.0)
        r.floor.playPause()
        var most = -1.0; var words = 0
        r.run(1000.0) { val sc = r.host.scene!!; for (a in sc.acts.values) a.ring?.let { most = maxOf(most, it) }; words += sc.doing().size }
        assertTrue(most > 0.9, "the ring spreads after the tap: $most")
        assertEquals(0, words, "no word under the count while it plays: it would come and go too fast to read")
    }

    @Test fun aLeadInStandsOnAFootThatWasOnlyTouchingBefore() {
        val r = rig("it", data = made, store = dance("test touches", "test touches", "test touches"))
        r.floor.playPause(); r.run(3000.0)
        r.floor.swipe(true); r.run(50.0)
        val sc = r.host.scene!!
        assertTrue(sc.title.contains(Texts.LEAD_IN_SUFFIX), "on the way into the second part: ${sc.title}")
        for (d in listOf('L', 'F')) {
            val a = sc.feet["$d.L"]!!; val b = sc.feet["$d.R"]!!
            assertTrue(abs(kotlin.math.hypot(a.x - b.x, a.y - b.y) - DanceData.STANCE) < 1e-6, "the touching foot of $d stands beside the other one: $a, $b")
        }
        assertTrue(sc.acts.isEmpty())
    }

    /** step forward to the next stop whose picture shows `count` */
    private fun Rig.stepTo(count: String) { repeat(40) { floor.swipe(true); run(300.0); if (host.scene!!.count == count) return }; error("no stop $count") }

    /** a loop's later rounds begin at beats whose last digits differ: the word and the arrows of an "&" must still be there */
    @Test fun aStopSaysItInTheLaterRoundsOfALoopToo() {
        // one that closes (chained into a long loop), and one that does not (danced again from its start after two beats)
        class Case(val name: String, val data: DanceData, val count: String, val words: List<String>, val arrows: Int)
        for (c in listOf(Case("test kicks", made, "7&", listOf(Texts.KICK), 0), Case("he goes on sooner", apart, "1&", listOf(Texts.KICK, Texts.TOUCH), 2))) {
            val r = rig(c.name, kind = Piece.ELEMENT, data = c.data, tempo = 6000.0)
            r.floor.playPause()
            for (pause in 1..60) {
                r.run(140.0)   // fourteen beats
                r.floor.playPause()
                assertFalse(r.floor.playing)
                r.stepTo(c.count)
                val sc = r.host.scene!!; val at = "${c.name}, ${c.count}, after beat ${r.player.beatNow()}"
                assertEquals(c.words, sc.doing().map { it.first }, at)
                assertEquals(c.words.toSet(), sc.acts.values.map { it.kind.word }.toSet(), at)
                assertEquals(c.arrows, sc.arrows.size, "$at: an arrow for a foot that swung out, none for one that kicks again in the same place")
                r.floor.playPause()
            }
        }
    }

    /** made-up elements in which the two do not move at the same moments */
    private val apart = DanceData.parse(File("../dance/editor/test/acts_ref.json").readText().let { text ->
        fun step(count: String, d: Char, f: Char, x: Int, y: Int, kind: String = "null") = """{"count": "$count", "dancer": "$d", "foot": "$f", "x": $x, "y": $y, "heading": 0, "kind": $kind}"""
        fun element(name: String, beats: Int, vararg steps: String) = """{"name": "$name", "start_state": "side", "end_state": "side", "beats": $beats, "leader_free_start": "L", "hands": [], "winding": true, "steps": [${steps.joinToString()}]}"""
        val states = Regex("\"states\": (\\{.*?\\}), \"elements\"").find(text)!!.groupValues[1]
        """{"states": $states, "elements": [${element("both", 4, step("1", 'L', 'L', 0, 10), step("1", 'F', 'R', 54, 10), step("2", 'L', 'R', 20, 10), step("2", 'F', 'L', 34, 10),
            step("3", 'L', 'L', 0, 0), step("3", 'F', 'R', 54, 0), step("4", 'L', 'R', 20, 0), step("4", 'F', 'L', 34, 0))},
            ${element("she touches last", 4, step("1", 'L', 'L', 0, 10), step("1", 'F', 'R', 54, 10), step("2", 'L', 'R', 20, 10), step("2", 'F', 'L', 34, 10),
            step("3", 'L', 'L', 0, 0), step("4", 'L', 'R', 20, 0), step("4", 'F', 'R', 60, 50, "\"touch\""))},
            ${element("she waits", 4, step("1", 'L', 'L', 0, 10), step("2", 'L', 'R', 20, 10), step("3", 'L', 'L', 0, 0), step("4", 'L', 'R', 20, 0),
            step("3", 'F', 'R', 54, 10), step("4", 'F', 'L', 34, 10))},
            ${element("he goes on sooner", 4, step("1", 'L', 'L', 0, 0), step("1", 'F', 'R', 54, 0), step("1&", 'L', 'R', 20, 40, "\"kick\""), step("1&", 'F', 'L', 34, 40, "\"touch\""),
            step("2", 'L', 'R', 20, 0), step("3", 'L', 'L', 0, 0), step("3", 'F', 'L', 34, 0), step("4", 'L', 'R', 20, 0), step("4", 'F', 'R', 54, 0))}]}"""
    })

    /** a dancer who waits when the part begins, and whose foot was out in a touch before it, stays where the lead-in stood */
    @Test fun nobodysFootJumpsWhenAPartBeginsAfterItsLeadIn() {
        val r = rig("it", data = apart, store = dance("both", "she touches last", "she waits", "both"), tempo = 120.0)
        r.floor.playPause(); r.run(2500.0)
        while (true) { r.floor.swipe(true); r.run(20.0); if (r.host.scene!!.title.contains("she waits")) break }   // into the part in which she stands still for two beats
        var last = r.host.scene!!.feet; var parted = false; var most = 0.0
        r.run(3500.0) {
            val sc = r.host.scene!!
            for ((k, p) in sc.feet) most = maxOf(most, kotlin.math.hypot(p.x - last[k]!!.x, p.y - last[k]!!.y))
            last = sc.feet; if (sc.title == "she waits" && sc.count == "2") parted = true
        }
        assertTrue(parted, "the part was danced: ${r.host.scene!!.title}")
        assertTrue(most < 4.0, "no foot moves further than this in 10 ms: $most cm")
    }

    /** every dance of every course (2026-12-25): a swipe while it plays goes to each of its parts in turn, through a lead-in that
     *  stands where the part begins (also where both dancers begin with the same foot, as in much of the Charleston) */
    @Test fun everyPartOfEveryCourseCanBeSwipedTo() {
        val courses = Courses.parse(File(assets, "courses.json").readText())
        for (course in courses.all) {
            val data = DanceData.parse(File(assets.parentFile, course.skeletons).readText()); val store = CompositionStore(File(assets.parentFile, course.compositions).readText())
            for (c in store.compositions) for (beats in listOf(2, 4)) {
                val r = rig(c.name, data = data, store = store); r.host.leadBeats = beats
                r.floor.playPause(); r.run(2500.0)
                // a part that begins sooner has none: the music has nothing before the beginning
                val starts = Piece.find(data, store, Piece.COMPOSITION, c.name)!!.compose(data, Piece.SWING).elements.zip(store.sequence(c)).filter { it.second.entryStart }.map { it.first.start }
                var parts = 0; var most = 0.0; var where = ""
                while (parts < 200) {
                    val before = r.player.plays; r.floor.swipe(true)
                    if (!r.floor.playing || r.player.plays == before) break   // past the last part
                    r.run(10.0); parts++
                    var last = r.host.scene!!.feet; val title = r.host.scene!!.title
                    assertTrue(title.contains(Texts.LEAD_IN_SUFFIX) || parts <= starts.count { it > 0 && it < beats }, "${course.name}, ${c.name}: a lead-in to part $parts: $title")
                    r.run(beats * 500.0 + 600) {   // the beats of the lead-in and the first of the part
                        val sc = r.host.scene!!
                        for ((k, p) in sc.feet) { val m = kotlin.math.hypot(p.x - last[k]!!.x, p.y - last[k]!!.y); if (m > most) { most = m; where = "${sc.title}, $k on ${sc.count}" } }
                        last = sc.feet
                    }
                    assertFalse(r.host.scene!!.title.contains(Texts.LEAD_IN_SUFFIX), "${course.name}, ${c.name}: the part has begun: ${r.host.scene!!.title}")
                }
                assertTrue(parts >= store.sequence(c).count { it.entryStart } - 2, "${course.name}, ${c.name}: $parts parts")
                assertTrue(most < 12.0, "${course.name}, ${c.name}: no foot jumps when a part begins: $most cm in 10 ms ($where)")
            }
            // and every version of every element opens, steps and plays
            for (name in data.names) for (i in data.variants(name).indices) {
                val clock = Clock(); val host = Host(clock); val floor = DanceFloor(data, store, Piece.ELEMENT, name, i, false, Player(clock, 120.0), host)
                assertNull(floor.error, "${course.name}: $name #$i"); floor.open()
                val r = Rig(clock, host, Player(clock, 120.0), floor)
                repeat(3) { floor.swipe(true); r.run(300.0) }; floor.playPause(); r.run(3000.0); assertTrue(floor.playing, "${course.name}: $name #$i plays on")
            }
        }
    }

    /** the user, 2026-12-26: "there shouldn't be a touch step between every two kick throughs": in Explore, where a figure loops, they touch once and then
     *  kick through and through; the count and the bottom bar go on with the end of the figure */
    @Test fun theKickThroughsGoOnWithoutTheirTouchStep() {
        val course = Courses.parse(File(assets, "courses.json").readText()).find("charleston")
        val data = DanceData.parse(File(assets.parentFile, course.skeletons).readText()); val store = CompositionStore(File(assets.parentFile, course.compositions).readText())
        val r = rig("kick throughs", kind = Piece.ELEMENT, data = data, store = store); assertEquals(7, r.host.cells, "the start position and the six counts")
        r.floor.playPause(); r.run(2010.0)
        val counts = ArrayList<String>(); val touches = ArrayList<Double>(); val shown = ArrayList<Int>(); var last = r.host.scene!!.feet
        r.run(30000.0) {   // sixty beats
            val sc = r.host.scene!!; val b = r.player.beatNow(); assertEquals("kick throughs", sc.title)
            if (counts.lastOrNull() != sc.count) counts.add(sc.count)
            if (shown.lastOrNull() != r.host.current) shown.add(r.host.current)
            if (sc.acts.values.any { it.kind == Kind.TOUCH && it.touch > 0.99 } && (touches.isEmpty() || b - touches.last() > 0.5)) touches.add(b)
            for ((k, p) in sc.feet) assertTrue(kotlin.math.hypot(p.x - last[k]!!.x, p.y - last[k]!!.y) < 12, "at beat $b the foot $k jumps"); last = sc.feet
        }
        assertEquals(1, touches.size, "one touch step in all: at $touches")
        val round = listOf("3", "4", "5", "6"); assertEquals(listOf("1", "2") + round + round + round, counts.take(14))
        assertEquals(shown.take(6).takeLast(4), shown.drop(6).take(4), "the bar goes back to the first kick: ${shown.take(12)}")
        // paused far into the loop: back by hand to the touch and on again, then play from there
        r.floor.tap(); assertFalse(r.floor.playing)
        while (r.host.scene!!.count != "1") { r.floor.swipe(false); r.run(400.0) }
        assertEquals(listOf(Pair(Texts.TOUCH, Colors.INK)), r.host.scene!!.doing())
        r.floor.swipe(true); r.run(400.0); assertEquals("2", r.host.scene!!.count); r.floor.swipe(true); r.run(400.0); assertEquals("3", r.host.scene!!.count); assertEquals(listOf(Pair(Texts.KICK, Colors.INK)), r.host.scene!!.doing())
        r.floor.playPause(); r.run(100.0); assertTrue(r.floor.playing && abs(r.player.beatNow() - 2.4) < 0.4, "from the third count: ${r.player.beatNow()}")
        // a swipe while it plays goes from one kick through to the next
        r.floor.swipe(true); assertTrue(abs(r.player.beatNow() - 6.0) < 0.05, "${r.player.beatNow()}"); r.run(100.0); r.floor.swipe(true); assertTrue(abs(r.player.beatNow() - 10.0) < 0.05, "${r.player.beatNow()}")
    }

    /** the user, 2026-12-26: "in the annotations call the side to side that is in hand to hand position "hand to hand" so for example instead of "side to
     *  side into side by side" write "hand to hand to side by side"" */
    @Test fun theCharlestonsAnnotationsSayHandToHand() {
        val course = Courses.parse(File(assets, "courses.json").readText()).find("charleston")
        val data = DanceData.parse(File(assets.parentFile, course.skeletons).readText()); val store = CompositionStore(File(assets.parentFile, course.compositions).readText())
        val r = rig(store.daily()!!.name, data = data, store = store)
        assertEquals(listOf("Basic Charleston", "kick the dog", "kick the dog turn", "kick throughs", "hand to hand", "hand to hand to side by side", "Jockey", "cutoff", "send out and bring back"), r.host.callouts.map { it.second })
        val titles = LinkedHashSet<String>(); r.floor.playPause(); r.run(100000.0) { titles.add(r.host.scene!!.title) }   // past the last of the hand to hand
        assertTrue("hand to hand" in titles, "and so does the title (user 2026-12-27): $titles")
        val said = r.player.spoken.map { it.first }; assertTrue("hand to hand, 8 times" in said && "hand to hand to side by side, 7 times" in said, "$said")
        val q = rig(CompositionStore.QUICK_RECAP, data = data, store = store)
        assertTrue(q.host.callouts.map { it.second }.containsAll(listOf("hand to hand", "hand to hand to side by side")) && q.host.callouts.none { it.second.contains("side to side") }, "${q.host.callouts}")
    }

    /** into every part of both dances of the Charleston, wherever the two stand there: the free foot stands beside the other one, also where the figure before
     *  left it behind the other one, across it or far out, and hand to hand both are turned alike */
    @Test fun theFeetStandSideBySideOnTheWayIntoAPart() {
        val course = Courses.parse(File(assets, "courses.json").readText()).find("charleston")
        val data = DanceData.parse(File(assets.parentFile, course.skeletons).readText()); val store = CompositionStore(File(assets.parentFile, course.compositions).readText())
        for (c in store.compositions) {
            val q = rig(c.name, data = data, store = store); q.floor.playPause(); q.run(2500.0); var parts = 0
            while (true) {
                val before = q.player.plays; q.floor.swipe(true)
                if (q.player.plays == before) break
                q.run(10.0); parts++; val sc = q.host.scene!!; assertTrue(sc.title.contains(Texts.LEAD_IN_SUFFIX), sc.title)
                for (d in listOf('L', 'F')) {
                    val a = sc.feet["$d.L"]!!; val b = sc.feet["$d.R"]!!
                    assertEquals(DanceData.STANCE, kotlin.math.hypot(a.x - b.x, a.y - b.y), 0.01, "${c.name}, ${sc.title}: $d's feet"); assertEquals(0.0, normAngle(a.h - b.h), 0.01, "${c.name}, ${sc.title}: $d's feet")
                }
                q.run(300.0)
            }
            assertTrue(parts > 5, "${c.name}: $parts parts")
        }
    }

    /** a canvas that only knows how wide a text is */
    private class Paper : Draw {
        val texts = ArrayList<Pair<String, Double>>(); var box: DoubleArray? = null
        override fun fillAll(color: Int) {}
        override fun line(x0: Double, y0: Double, x1: Double, y1: Double, color: Int, width: Double) {}
        override fun fillRect(l: Double, t: Double, r: Double, b: Double, color: Int) {}
        override fun strokeRect(l: Double, t: Double, r: Double, b: Double, color: Int, width: Double) {}
        override fun fillRoundRect(l: Double, t: Double, r: Double, b: Double, radius: Double, color: Int) { box = doubleArrayOf(l, t, r, b) }
        override fun beginPath() {}
        override fun moveTo(x: Double, y: Double) {}
        override fun lineTo(x: Double, y: Double) {}
        override fun cubicTo(x1: Double, y1: Double, x2: Double, y2: Double, x3: Double, y3: Double) {}
        override fun closePath() {}
        override fun fillPath(color: Int) {}
        override fun strokePath(color: Int, width: Double, dash: DoubleArray?) {}
        override fun strokeArc(cx: Double, cy: Double, r: Double, startDeg: Double, sweepDeg: Double, color: Int, width: Double) {}
        override fun save() {}
        override fun clipRect(l: Double, t: Double, r: Double, b: Double) {}
        override fun restore() {}
        override fun text(s: String, x: Double, y: Double, size: Double, color: Int, weight: FontWeight, align: TextAlign) { texts.add(Pair(s, y)) }
        override fun textWidth(s: String, size: Double, weight: FontWeight) = s.length * size * 0.55
    }

    /** "write the next element while the touch step is going on" (the user, 2026-12-26): on a phone's low screen the name's box takes a third of the floor. While
     *  they step in place the feet are below it from the first moment (a skip is a cut, also when the part is danced metres away) until the part begins, side by side also the foot that is on
     *  its way to the first step, and the camera holds still; when the part begins the picture goes back up without a jump. */
    @Test fun theFeetStandBelowTheNameOnTheWayIntoAPart() {
        val course = Courses.parse(File(assets, "courses.json").readText()).find("charleston")
        val data = DanceData.parse(File(assets.parentFile, course.skeletons).readText()); val store = CompositionStore(File(assets.parentFile, course.compositions).readText())
        val r = rig(store.daily()!!.name, data = data, store = store); r.floor.playPause(); r.run(2500.0)
        val picture = FloorPicture(1.0); picture.setSize(800.0, 360.0); val paper = Paper()
        for (beats in listOf(2, 4)) { r.host.leadBeats = beats; repeat(4) {   // into parts side by side, and hand to hand
            r.floor.swipe(true); var last: Map<String, Double>? = null; var stood: Map<String, Placement>? = null; var seen = 0; val start = r.player.beatNow() + beats; val scales = ArrayList<Double>()
            r.run(beats * 500.0 + 900) {
                val sc = r.host.scene!!; picture.setScene(sc, r.clock.ms); paper.box = null; picture.draw(paper, r.clock.ms)
                val on = sc.feet.mapValues { (_, p) -> picture.middle - (p.y - picture.cy) * picture.scale }   // px from the top
                if (r.player.beatNow() < start - 1e-6) {
                    seen++; scales.add(picture.scale); val box = paper.box!!; assertTrue(sc.title.contains(Texts.LEAD_IN_SUFFIX)); if (stood == null) stood = sc.feet
                    for ((k, v) in on) if ("to hand to hand" !in sc.title || sc.feet[k] == stood!![k]) assertTrue(v - 14 * picture.scale > box[3] && v + 14 * picture.scale < 360, "$beats beats, ${sc.title}, ${sc.count}: the foot $k is at $v (${picture.scale} px a cm), the box ends at ${box[3]}")
                }
                last?.let { was -> for ((k, v) in on) assertTrue(abs(v - was[k]!!) < 45, "${sc.title}, ${sc.count}: the foot $k jumps on the screen from ${was[k]} to $v") }
                last = on
            }
            assertTrue(seen > 60, "$seen frames of the way in"); assertTrue(scales.max() - scales.min() < 0.01, "the camera holds still: ${scales.min()} to ${scales.max()} px a cm")
        } }
    }

    /** the picture of a stop is taken before anybody goes on: a kick on 1& is still up when only she waits until 3 */
    @Test fun aStopStandsStillForBoth() {
        val r = rig("he goes on sooner", kind = Piece.ELEMENT, data = apart)
        r.stepTo("1&")
        val sc = r.host.scene!!; val foot = sc.feet["L.R"]!!
        assertTrue(abs(foot.x - 20) < 0.1 && abs(foot.y - 40) < 0.1, "his foot is where it kicks, not on its way to 2: $foot")
        assertTrue(sc.acts["L.R"]!!.let { it.kind == Kind.KICK && it.lift > 0.99 }, "up in the air: ${sc.acts}")
        assertEquals(Kind.TOUCH, sc.acts["F.L"]!!.kind)
        assertEquals(listOf(Pair(Texts.KICK, Colors.LEADER), Pair(Texts.TOUCH, Colors.FOLLOWER)), sc.doing())
        for (d in listOf('L', 'F')) assertTrue(sc.weights[d]!!.values.any { it > 0.999 }, "each stands on the other foot: ${sc.weights}")
    }
}
