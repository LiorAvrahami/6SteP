package org.lior.sixstep

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.round
import kotlin.math.sin

/** cm, top view: x to the leader's starting right, y to his starting front; heading in degrees, clockwise from +y. */
data class Placement(val x: Double, val y: Double, val h: Double)

/** a dancer's other foot */
fun otherFoot(foot: Char): Char = if (foot == 'L') 'R' else 'L'

/** an angle in degrees as -180 .. 180 (model.norm_angle) */
fun normAngle(a: Double): Double = (a + 180.0).mod(360.0) - 180.0

/** Which feet are free, that is, which foot of each dancer moves next: his and hers, each "L" or "R", or "LR" (either) after a
 *  landing on both feet. Hers is the mirror of his unless they dance on the same foot, as in much of the Charleston. */
data class Free(val his: String, val hers: String) {
    constructor(his: Char, hers: Char = otherFoot(his)) : this(his.toString(), hers.toString())
    operator fun get(dancer: Char): String = if (dancer == 'L') his else hers
    /** one word for them (model.feet_key): "L" or "R", his, when hers is the mirror of it; "LL", "RR" when it is the same */
    val key: String get() = if (his.length == 1 && hers == otherFoot(his[0]).toString()) his else his + hers
    /** something that may begin with these feet can be danced when `now` is what is free */
    fun fits(now: Free): Boolean = his.any { it in now.his } && hers.any { it in now.hers }
    /** the same with each dancer's other foot */
    fun other(): Free = Free(his.map { otherFoot(it) }.joinToString(""), hers.map { otherFoot(it) }.joinToString(""))
}

/** What a foot does on a count when it does not step (model.KINDS; the user, 2026-12-24, on the Charleston: "sometimes on a
 *  beat, like you move the leg, but you don't transfer your weight to it"): a touch only taps the floor, a kick swings
 *  through the air. The other foot keeps the weight, and the same foot moves again next. No kind: a step, which takes it. */
enum class Kind(val word: String) {
    TOUCH("touch"), KICK("kick");
    companion object { fun of(word: String): Kind? = values().firstOrNull { it.word == word } }
}

data class Step(
    val count: String, val dancer: Char, val foot: Char, val code: String,
    val x: Double, val y: Double, val heading: Double, val exempt: Boolean, val note: String, val src: String,
    val via: List<Pair<Double, Double>> = emptyList(),   // the anchors of the foot's curved path from its previous place (the user's)
    val kind: Kind? = null,       // null: a step, which takes the weight,
    val both: Boolean = false     // or, with this, half of it: the dancer then stands on both feet (a mess around, a squat), and either may go next
)

data class Element(
    val name: String, val startState: String, val endState: String, val beats: Int,
    val leaderFreeStart: Char, val source: String, val notes: String,
    val steps: List<Step>, val hands: List<Pair<String, List<String>>>,
    val followerFreeStart: Char = otherFoot(leaderFreeStart),  // the mirror of his, unless the element says otherwise
    val draft: Boolean = false,      // read from a class video, and not taken over by the user yet
    val borrowed: Boolean = false,   // another course's, here because this course's dances need it (dance/courses.py)
    val and: Double? = null,         // where its "&" falls in the beat, when not at the music's swing: half way, for the boogie's kicks between two steps
    val leave: Map<Char, List<Pair<Double, Double>>> = emptyMap()   // by dancer: the points that the free foot passes when it leaves this element, on the first move of the next one
) {
    /** the foot a dancer stands on at the end and its place (model.stands_at_end): the last one that landed when both carry; its place
     *  in the start position when that foot never moved (the other one taps, or stood out and came back) */
    fun standsAtEnd(dancer: Char, start: Map<String, Placement>): Pair<Char, Placement> {
        val free = endFree[dancer]
        val foot = if (free.length == 1) otherFoot(free[0]) else steps.last { it.dancer == dancer && it.kind == null }.foot
        val row = steps.lastOrNull { it.dancer == dancer && it.foot == foot }
        return Pair(foot, if (row != null) Placement(row.x, row.y, row.heading) else start["$dancer.$foot"] ?: Placement(0.0, 0.0, 0.0))
    }
    /** the foot each dancer moves first */
    val free: Free get() = Free(leaderFreeStart, followerFreeStart)
    /** the feet that land with weight on a count: two when the dancer lands a jump on it */
    private fun landsOn(dancer: Char, count: String): Set<Char> = steps.filter { it.dancer == dancer && it.count == count && it.kind == null }.map { it.foot }.toSet()
    /** the feet that may be free when it begins (model.may_begin): as `free` says, or either for a dancer who begins it with a
     *  landing on both feet, because a jump takes off from any foot */
    val mayBegin: Free by lazy {
        fun of(d: Char, first: Char): String = if (landsOn(d, steps.first { it.dancer == d }.count).size == 2) "LR" else first.toString()
        Free(of('L', leaderFreeStart), of('F', followerFreeStart))
    }
    /** which foot is free for each dancer at the end (model.element_free_feet_end): the one that does not carry the weight; for one
     *  who stands on both feet either, or the one that touched or kicked since; for one who only touches and kicks, that foot */
    val endFree: Free by lazy {
        fun of(d: Char): String {
            val mine = steps.filter { it.dancer == d }
            val k = mine.indexOfLast { it.kind == null }
            return when {
                k < 0 -> mine.last().foot.toString()
                landsOn(d, mine[k].count).size < 2 && !mine[k].both -> otherFoot(mine[k].foot).toString()
                k < mine.size - 1 -> mine.last().foot.toString()
                else -> "LR"
            }
        }
        Free(of('L'), of('F'))
    }
    fun baseCount(): Double = steps.minOf { countTime(it.count, 0.0) }
}

data class DanceState(val name: String, val feet: Map<String, Placement>, val leaderFree: Char, val hands: List<String>, val desc: String)

fun countTime(count: String, swing: Double): Double {
    val c = count.trim()
    val and = c.endsWith("&")
    val n = c.trimEnd('&').trim().toInt()
    return n - 1 + (if (and) swing else 0.0)
}

fun fwd(h: Double): Pair<Double, Double> { val r = h * PI / 180.0; return Pair(sin(r), cos(r)) }
fun right(h: Double): Pair<Double, Double> { val r = h * PI / 180.0; return Pair(cos(r), -sin(r)) }

/** A rigid transform: local skeleton coordinates -> world, defined by the leader's left foot in natural stance. */
data class Frame(val x: Double, val y: Double, val h: Double) {
    fun apply(p: Placement): Placement {
        val f = fwd(h); val rt = right(h)
        return Placement(x + p.x * rt.first + p.y * f.first, y + p.x * rt.second + p.y * f.second, p.h + h)
    }
    fun apply(px: Double, py: Double, ph: Double): Placement = apply(Placement(px, py, ph))
    /** a place in the world as this frame has it: the other way round */
    fun back(p: Placement): Placement {
        val f = fwd(h); val rt = right(h); val dx = p.x - x; val dy = p.y - y
        return Placement(dx * rt.first + dy * rt.second, dx * f.first + dy * f.second, p.h - h)
    }
}

/** `leadIn`: the name of the element with which the dancers come into a part of a composition that a swipe went to (courses.json, "lead_in"); a course
 *  without one has the two triple steps on the spot */
class DanceData(val states: Map<String, DanceState>, val elements: List<Element>, val leadIn: String? = null) {
    val names: List<String> = elements.map { it.name }.distinct()
    /** every version that can be danced in this condition, in list order (several may, ending apart: 2026-10-25) */
    fun candidates(name: String, state: String, free: Free): List<Element> =
        elements.filter { it.name == name && it.startState == state && it.mayBegin.fits(free) }
    fun variants(name: String): List<Element> = elements.filter { it.name == name }

    companion object {
        const val STANCE = 20.0
        /** the dance data from the text of skeletons.json */
        fun parse(text: String): DanceData {
            val root = Json.obj(text)
            val states = LinkedHashMap<String, DanceState>()
            val sj = root.obj("states")
            for (key in sj.keys) {
                val o = sj.obj(key)
                val feet = LinkedHashMap<String, Placement>()
                val fj = o.obj("feet")
                for (fk in fj.keys) {
                    val a = fj.arr(fk)
                    feet[fk] = Placement(a.num(0), a.num(1), a.num(2))
                }
                states[key] = DanceState(key, feet, o.optStr("leader_free", "L").firstOrNull() ?: 'L', o.optArr("hands").strings(), o.optStr("desc", ""))
            }
            fun points(a: JsonArr) = (0 until a.size).map { q -> val p = a.arr(q); Pair(p.num(0), p.num(1)) }
            val elements = ArrayList<Element>()
            val ej = root.arr("elements")
            for (i in 0 until ej.size) {
                val e = ej.obj(i)
                val steps = ArrayList<Step>()
                var known = true   // every kind of step in it is one this app can dance
                val stj = e.arr("steps")
                for (k in 0 until stj.size) {
                    val s = stj.obj(k)
                    val via = ArrayList<Pair<Double, Double>>()
                    s.optArr("via")?.let { via.addAll(points(it)) }
                    val word = s.optStr("kind", ""); val kind = Kind.of(word); val both = word == "both"
                    if (word.isNotEmpty() && kind == null && !both) known = false
                    steps.add(Step(s.str("count"), s.str("dancer")[0], s.str("foot")[0], s.optStr("code", ""),
                        s.num("x"), s.num("y"), s.num("heading"), s.optBool("exempt", false), s.optStr("note", ""), s.optStr("src", ""), via, kind, both))
                }
                val hands = ArrayList<Pair<String, List<String>>>()
                val hj = e.optArr("hands")
                if (hj != null) for (k in 0 until hj.size) {
                    val h = hj.obj(k)
                    hands.add(Pair(h.text("count"), h.optArr("hands").strings()))
                }
                // an element still being written in the editor, with no steps yet for one of the dancers, is left out
                // until it has them (it could not be danced, and its end would be unknown); model.element_problem
                if (!known || listOf('L', 'F').any { d -> steps.none { it.dancer == d } }) continue
                val his = e.optStr("leader_free_start", "L").firstOrNull() ?: 'L'
                elements.add(Element(e.str("name"), e.str("start_state"), e.str("end_state"), e.int("beats"),
                    his, e.optStr("source", ""), e.optStr("notes", ""), steps, hands, e.optStr("follower_free_start", "").firstOrNull() ?: otherFoot(his),
                    e.optBool("draft", false), e.optBool("borrowed", false), e.optNum("and", 0.0).takeIf { it > 0 },
                    e.optObj("leave")?.let { o -> o.keys.associate { d -> d[0] to points(o.arr(d)) } } ?: emptyMap()))
            }
            return DanceData(states, elements, root.optStr("lead_in", "").ifEmpty { null })
        }
    }
}

// ------------------------------------------------------------------ compositions

/** An entry of a composition: an element name, a sub-composition name, either followed by " x N", or "say: text" (an annotation).
 *  An entry in parentheses is quiet: danced but never announced, and not a stop for the player's swipes (a bridge between
 *  two elements that do not fit together, or a warm-up). */
data class Entry(val name: String, val times: Int, val say: String?, val quiet: Boolean = false, val end: String? = null) {
    companion object {
        private val RE = Regex("^(.*?)\\s*(?:[xX×]\\s*(\\d+))?\\s*$")
        /** the pinned ending: "triple step x2 → facing" (since 2026-10-25; model.parse_entry_full, the editor's parseEntryFull) */
        private val END = Regex("\\s*(?:→|->)\\s*([A-Za-z_]+)\\s*$")
        /** elements that changed their name: an entry under the old name means the new one, with the ending the old
         *  element had. Only a composition kept on a phone from the time it had an editor can still hold such an entry
         *  (the shipped file was changed with the element). 2026-11-21: the "underarm bringback" became the follower
         *  underarm pass from face to face to side by side (the user: "change underarm bringback to be simply
         *  underarm pass from facing to side to side"). */
        val RENAMED = mapOf("underarm bringback" to Pair("follower underarm pass", "side"))
        fun parse(entry: String): Entry {
            var t = entry.trim()
            if (t.lowercase().startsWith("say:")) return Entry("", 1, t.substring(4).trim())
            val quiet = t.length > 2 && t.startsWith("(") && t.endsWith(")")
            if (quiet) t = t.substring(1, t.length - 1).trim()
            var end: String? = null
            val em = END.find(t)
            if (em != null) { end = em.groupValues[1]; t = t.substring(0, em.range.first).trim() }
            val m = RE.matchEntire(t) ?: return Entry(t, 1, null, quiet, end)
            val times = m.groupValues[2].toIntOrNull() ?: 1
            val name = m.groupValues[1].trim()
            RENAMED[name]?.let { (now, ending) -> return Entry(now, maxOf(1, times), null, quiet, end ?: ending) }
            return Entry(name, maxOf(1, times), null, quiet, end)
        }
    }
    fun text(): String = if (say != null) "say: $say" else ((if (times > 1) "$name x$times" else name) + (if (end != null) " → $end" else "")).let { if (quiet) "($it)" else it }
}

/** `revision` is bumped in the shipped file when a shipped composition is changed; `edited` marks a copy the user changed on
 *  the phone, which a newer shipped revision then leaves alone (see CompositionStore.load); `draft`: as an element's. */
class Composition(
    var name: String, var startState: String, var repeat: Int,
    val elements: MutableList<String>, var notes: String, var isSub: Boolean,
    var revision: Int = 0, var edited: Boolean = false, val draft: Boolean = false
) {
    companion object {
        fun fromJson(o: JsonObj, isSub: Boolean): Composition = Composition(
            o.str("name"), o.optStr("start_state", "side"), maxOf(1, o.optInt("repeat", 1)),
            o.optArr("elements").strings().toMutableList(), o.optStr("notes", ""), isSub,
            o.optInt("revision", 0), o.optBool("edited", false), o.optBool("draft", false))
    }
}

/** One element of a flat sequence, with where it came from. */
data class SeqItem(val name: String, val group: String?, val annotation: String?, val entryIndex: Int, val entryStart: Boolean, val entryLabel: String,
                   val end: String? = null,     // the pinned ending, or null: the composer chooses
                   val free: Free? = null)      // the same for the feet it begins with: one version of an element, and no other

/** Compositions and sub-compositions: the shipped file (`shippedText`, compositions.json) and, when a phone kept a copy
 *  from the time it had an editor (before 2026-10-28), that copy (`savedText`), which still loads; plus the quick recap,
 *  made here from the daily exercise when the shipped file has none. */
class CompositionStore(private val shippedText: String, private val savedText: String? = null) {
    companion object {
        const val QUICK_RECAP = "Quick recap"
        /** shipped compositions that changed their name: a copy a phone kept under the old name is the same composition, so
         *  that the newer shipped revision replaces it instead of standing beside it (daily() would pick the old one) */
        val RENAMED = mapOf("5 minutes exercise" to "3 minutes exercise")   // 2026-11-16: the daily exercise got shorter
    }
    val compositions = ArrayList<Composition>()
    val subs = ArrayList<Composition>()

    init { load() }

    fun load() {
        compositions.clear(); subs.clear()
        val shipped = Json.obj(shippedText)
        val saved = savedText?.let { Json.obj(it) }
        readInto(saved ?: shipped)
        // shipped compositions the user's file does not know yet are added, so a new release can bring new ones; a shipped
        // composition with a newer revision replaces the phone's copy unless the user edited that copy (theirs stays)
        if (saved != null) {
            val sc = shipped.optArr("compositions"); val ss = shipped.optArr("sub_compositions")
            if (sc != null) for (i in 0 until sc.size) merge(compositions, Composition.fromJson(sc.obj(i), false))
            if (ss != null) for (i in 0 until ss.size) merge(subs, Composition.fromJson(ss.obj(i), true))
        }
        if (find(QUICK_RECAP) == null) quickRecap()?.let { compositions.add(it) }
    }

    /** "Quick recap" (user 2026-10-28: all the elements we learned one after the other without repetitions). Since
     *  2026-11-16 it ships in compositions.json (every element once, in the order the user learned them, with quiet
     *  bridges), and this is only the fallback when it is missing: every entry of the daily exercise once, in its order,
     *  the quiet bridges kept, no annotations. Never saved. */
    private fun quickRecap(): Composition? {
        val d = daily() ?: return null
        val once = d.elements.filter { !it.trim().lowercase().startsWith("say:") }.map { Entry.parse(it).copy(times = 1).text() }
        return Composition(QUICK_RECAP, d.startState, 1, once.toMutableList(), "", false, draft = d.draft)
    }

    private fun merge(into: ArrayList<Composition>, shipped: Composition) {
        val i = into.indexOfFirst { it.name == shipped.name }
        if (i < 0) into.add(shipped)
        else if (shipped.revision > into[i].revision && !into[i].edited) into[i] = shipped
    }

    private fun readInto(doc: JsonObj) {
        val sc = doc.optArr("compositions"); val ss = doc.optArr("sub_compositions")
        if (sc != null) for (i in 0 until sc.size) {
            val c = Composition.fromJson(sc.obj(i), false)
            c.name = RENAMED[c.name] ?: c.name   // a copy kept under a name the shipped file has since changed
            compositions.add(c)
        }
        if (ss != null) for (i in 0 until ss.size) subs.add(Composition.fromJson(ss.obj(i), true))
    }

    fun find(name: String): Composition? = compositions.firstOrNull { it.name == name }
    fun daily(): Composition? = compositions.firstOrNull { it.name.contains("exercise", ignoreCase = true) } ?: compositions.firstOrNull()

    /** Expand sub-composition names and "x N" repeats into a flat list of elements with their group labels and annotations.
     *  Inside a sub-composition its own name (or that of one it is inside) means the element of that name (2026-10-25). */
    fun expand(entries: List<String>, depth: Int = 0, prefix: String? = null, inside: Set<String> = emptySet()): List<SeqItem> {
        val out = ArrayList<SeqItem>()
        val counters = HashMap<String, Int>()
        var pendingSay: String? = null
        entries.forEachIndexed { idx, raw ->
            val e = Entry.parse(raw)
            if (e.say != null) { pendingSay = (pendingSay?.let { "$it. " } ?: "") + e.say; return@forEachIndexed }
            val sub = if (depth < 6 && e.name !in inside) subs.firstOrNull { it.name == e.name } else null
            val label = if (e.times > 1) "${e.name} x${e.times}" else e.name
            val announced = !e.quiet   // a quiet entry has no entry start: nothing announces it and the swipes pass over it
            for (rep in 0 until e.times) {
                if (sub != null) {
                    val n = (counters[e.name] ?: 0) + 1; counters[e.name] = n
                    val group = prefix?.let { "$it / " } .orEmpty() + "${e.name} #$n"
                    val inner = expand(sub.elements, depth + 1, group, inside + e.name)
                    inner.forEachIndexed { j, it ->
                        val first = rep == 0 && j == 0
                        out.add(SeqItem(it.name, group, if (first) pendingSay else null, idx, first && announced, label, it.end))
                    }
                } else {
                    out.add(SeqItem(e.name, prefix, if (rep == 0) pendingSay else null, idx, rep == 0 && announced, label, e.end))
                }
                if (rep == 0) pendingSay = null
            }
        }
        return out
    }

    fun sequence(c: Composition): List<SeqItem> {
        val one = expand(c.elements)
        val out = ArrayList<SeqItem>()
        for (r in 0 until c.repeat) out.addAll(one)
        return out
    }
}

// ------------------------------------------------------------------ composing a sequence into a world timeline

data class CStep(
    val t: Double, val count: String, val dancer: Char, val foot: Char,
    val x: Double, val y: Double, val heading: Double, val element: Int, val hands: List<String>, val filler: Boolean,
    val via: List<Pair<Double, Double>> = emptyList(), val kind: Kind? = null, val both: Boolean = false,
    val out: Int = 0              // how many points of `via`, the first ones, are the way out of the element before (Element.leave)
)

data class CElement(
    val name: String, val start: Double, val beats: Int, val startState: String, val endState: String,
    val free: Free, val endFree: Free, val filler: Boolean, val group: String?, val annotation: String?,
    val entryIndex: Int, val entryStart: Boolean, val entryLabel: String,
    val and: Double? = null,      // see Element.and
    val frame: Frame? = null      // where its own frame, in which its positions and steps are written, lies in the world
)

/** `closes`: it can be danced again straight after itself (it ends in the position it started from, the same feet free) */
class Composed(
    val steps: List<CStep>, val elements: List<CElement>, val start: Map<String, Placement>, val startHands: List<String>,
    val startState: String, val startFree: Free, val endState: String, val endFree: Free, val length: Double, val errors: List<String>,
    val closes: Boolean = false
)

object Composer {
    const val FILLER = "triple step"
    /** the note of a step whose foot, once it is free, says nothing about how the couple stands (model.LOOSE) */
    const val LOOSE = "loose"

    /** How an element joins the dance (the user's rule, 2026-10-26; model.couple_frame): its start position is turned and
     *  moved so that it has the same anchor point (the middle between his and her weight-bearing feet) and the same direction
     *  from the leader to the follower (the middle of his feet to the middle of hers) as where the dancers really are.
     *  Weighted feet do not move at the join. With no direction (both on one spot) the fallback frame is kept. */
    fun coupleFrame(start: Map<String, Placement>, real: Map<String, Placement>, fallback: Frame, weighted: List<String>): Frame {
        val keys = listOf("L.L", "L.R", "F.L", "F.R")
        if (keys.any { start[it] == null || real[it] == null }) return fallback
        fun mid(m: Map<String, Placement>, d: Char) = Pair((m["$d.L"]!!.x + m["$d.R"]!!.x) / 2, (m["$d.L"]!!.y + m["$d.R"]!!.y) / 2)
        val w = if (weighted.all { it in keys }) weighted else keys
        val c0x = w.sumOf { start[it]!!.x } / w.size; val c0y = w.sumOf { start[it]!!.y } / w.size
        val c1x = w.sumOf { real[it]!!.x } / w.size; val c1y = w.sumOf { real[it]!!.y } / w.size
        val l0 = mid(start, 'L'); val f0 = mid(start, 'F'); val l1 = mid(real, 'L'); val f1 = mid(real, 'F')
        if (hypot(f0.first - l0.first, f0.second - l0.second) <= 1.0 || hypot(f1.first - l1.first, f1.second - l1.second) <= 1.0) return fallback
        val h = (atan2(f1.first - l1.first, f1.second - l1.second) - atan2(f0.first - l0.first, f0.second - l0.second)) * 180.0 / PI
        val rc = Frame(0.0, 0.0, h).apply(c0x, c0y, 0.0)
        return Frame(c1x - rc.x, c1y - rc.y, h)
    }

    /** The frame of a position that is turned by h, with the foot that a dancer stands on in its place (model.frame_on): `stand`:
     *  where the position has that foot, `real`: where it is. A foot may point elsewhere than its dancer faces (hand to hand), so
     *  h is given. */
    fun frameOn(stand: Placement, real: Placement, h: Double): Frame {
        val r = right(h); val f = fwd(h)
        return Frame(real.x - stand.x * r.first - stand.y * f.first, real.y - stand.x * r.second - stand.y * f.second, h)
    }

    /** The four feet as the dancers stand on them (model.stood): a foot that is out in a touch or a kick (`acts`: its key ->
     *  what it did last) counts where the position they are in (`position`: its four feet) has it, seen from the foot that carries
     *  the weight; and so does a foot that was left behind by half a turn on the spot (leftBehind). The dancer faces where the leg
     *  that is out points (model.faces): in hand to hand the leg with the weight is turned 30 degrees towards the partner, while the
     *  kicks go straight on (the user, 2026-12-25). */
    fun stood(feet: Map<String, Placement>, acts: Map<String, Kind?>, free: Free, position: Map<String, Placement>, loose: Set<String> = emptySet()): Map<String, Placement> {
        val out = HashMap(feet)
        for ((k, out0) in feet) {
            val o = "${k[0]}.${otherFoot(k[2])}"; val on = feet[o] ?: continue; val here = position[k] ?: continue; val there = position[o] ?: continue
            val behind = free[k[0]] == k[2].toString() && leftBehind(feet, free, k[0], position, loose)
            if (acts[k] == null && !behind) continue
            out[k] = frameOn(there, on, if (behind) on.h - there.h else out0.h - here.h).apply(here.x, here.y, here.h)
        }
        return out
    }

    /** Whether a dancer's free foot was left behind by a turn on the other one (model.left_behind): after half a turn on the spot,
     *  heel to heel, it still points the other way, more than 135 degrees off. It goes on with the dancer's next move. So does a
     *  foot whose step says so (`loose`: the feet whose last step has the note LOOSE): where it lies says nothing about how the couple stands. */
    private fun leftBehind(feet: Map<String, Placement>, free: Free, d: Char, position: Map<String, Placement>, loose: Set<String>): Boolean {
        val f = free[d]; if (f.length != 1) return false; val o = otherFoot(f[0])
        if ("$d.$f" in loose) return true
        val a = feet["$d.$f"] ?: return false; val b = feet["$d.$o"] ?: return false
        return abs(normAngle(a.h - b.h - ((position["$d.$f"]?.h ?: 0.0) - (position["$d.$o"]?.h ?: 0.0)))) > 135.0
    }

    /** "his left and her right foot" (model.feet_words) */
    private fun feetWords(f: Free): String {
        fun w(s: String) = when (s) { "L" -> "left"; "R" -> "right"; else -> "left or right" }
        return "his ${w(f.his)} and her ${w(f.hers)} foot"
    }

    /** The world timeline of a list of elements (model.compose). `begin`: which foot of each is free at the start; without it the
     *  state's own (his left, her right), or, when the sequence cannot be danced from there but can with other feet free (it opens
     *  with a Charleston figure danced on the same foot), those. */
    fun compose(
        data: DanceData, sequence: List<SeqItem>, startState: String, swing: Double,
        begin: Free? = null, padToLoop: Boolean = false
    ): Composed {
        val errors = ArrayList<String>()
        val state0 = data.states[startState] ?: return Composed(emptyList(), emptyList(), emptyMap(), emptyList(), startState, Free('L'), startState, Free('L'), 0.0, listOf("unknown state $startState"))
        var frame = Frame(0.0, 0.0, 0.0)
        // each foot's last world heading, winding included (headings are not wrapped since 2026-10-25)
        val lastH = HashMap<String, Double>()
        for ((k, p) in state0.feet) lastH[k] = p.h
        val cur = HashMap<String, Placement>(state0.feet)   // where every foot is in the world
        val acts = HashMap<String, Kind?>()                 // and what it did there last: a touch, a kick, or null, a step
        val loose = HashSet<String>()                       // the feet that say nothing about how the couple stands (their last step says so)
        var state = startState
        var free = begin ?: Free(state0.leaderFree)
        var hands: List<String> = state0.hands
        var t = 0.0
        var leave = emptyMap<Char, List<Pair<Double, Double>>>()   // the element's before (Element.leave), in the world
        val steps = ArrayList<CStep>()
        val elements = ArrayList<CElement>()
        var first: Element? = null

        fun add(elem: Element, item: SeqItem?, filler: Boolean) {
            val idx = elements.size
            if (first == null) first = elem
            val base = elem.baseCount()
            val changes = elem.hands.associate { it.first to it.second }
            val seen = HashSet<String>()
            // the element's headings assume its start state's: a foot that arrives wound by a full turn keeps it
            val stFeet = data.states[state]?.feet ?: state0.feet
            // his and her weight-bearing foot: the one that is not free (for one who stands on both, the one this element leaves standing)
            val weighted = listOf('L', 'F').map { d -> "$d.${otherFoot((if (free[d].length == 1) free else elem.free)[d][0])}" }
            frame = coupleFrame(stFeet, stood(cur, acts, free, stFeet, loose), frame, weighted)   // the join: the middle of the weighted feet and his-to-her direction stay
            elements.add(CElement(elem.name, t, elem.beats, state, elem.endState, elem.free, elem.endFree, filler,
                item?.group, item?.annotation, item?.entryIndex ?: -1, item?.entryStart ?: false, item?.entryLabel ?: elem.name, elem.and, frame))
            val wind = HashMap<String, Double>()
            for ((k, h) in lastH) {
                val nominal = frame.h + (stFeet[k]?.h ?: 0.0)
                wind[k] = 360.0 * round((h - nominal) / 360.0)
            }
            // a foot left behind by half a turn follows the way its dancer turned, not the other way round
            for (d in listOf('L', 'F')) if (leftBehind(cur, free, d, stFeet, loose)) wind["$d.${free[d]}"] = wind["$d.${otherFoot(free[d][0])}"] ?: 0.0
            val moved = HashSet<Char>()
            for (s in elem.steps) {
                if (changes.containsKey(s.count) && seen.add(s.count)) hands = changes[s.count]!!
                val w = frame.apply(s.x, s.y, s.heading)
                val key = "${s.dancer}.${s.foot}"
                val wh = w.h + (wind[key] ?: 0.0)
                lastH[key] = wh
                cur[key] = Placement(w.x, w.y, wh); acts[key] = s.kind
                if (s.note == LOOSE) loose.add(key) else loose.remove(key)
                val own = s.via.map { v -> val q = frame.apply(v.first, v.second, 0.0); Pair(q.x, q.y) }
                // a dancer's first move with the free foot leaves the place where the element before left it: round the standing foot,
                // where that one says so. From the start position it goes straight (the user, 2026-12-26)
                val out = if (moved.add(s.dancer) && free[s.dancer] == s.foot.toString()) leave[s.dancer] ?: emptyList() else emptyList()
                steps.add(CStep(t + countTime(s.count, elem.and ?: swing) - base, s.count, s.dancer, s.foot, w.x, w.y, wh, idx, hands, filler, out + own, s.kind, s.both, out.size))
            }
            leave = elem.leave.mapValues { (_, way) -> way.map { p -> val q = frame.apply(p.first, p.second, 0.0); Pair(q.x, q.y) } }
            // the end frame (model.element_end_frame): where the position it ends in stands, from the foot the leader stands on then
            val (foot, last) = elem.standsAtEnd('L', stFeet); val end = data.states[elem.endState]?.feet
            val nominal = end?.get("L.$foot") ?: Placement(if (foot == 'L') 0.0 else DanceData.STANCE, 0.0, 0.0)
            val out = elem.steps.lastOrNull { it.dancer == 'L' }?.takeIf { it.kind != null && it.foot != foot }
            val turned = if (out != null) out.heading - (end?.get("L.${otherFoot(foot)}")?.h ?: 0.0) else last.h - nominal.h
            val own = frameOn(nominal, last, turned); val ef = frame.apply(own.x, own.y, own.h)
            frame = Frame(ef.x, ef.y, ef.h)
            free = elem.endFree
            state = elem.endState
            t += elem.beats
        }

        // which version of each element (several may start alike and end apart, 2026-10-25): from the back, the conditions
        // from which the rest can still be danced; from the front, the first version that honours the pin and keeps the rest
        // possible (model.compose does the same)
        // a condition: the state, his free foot, hers
        val feas = arrayOfNulls<Set<Triple<String, Char, Char>>>(sequence.size + 1)   // null: anything may follow
        fun keeps(c: Element, i: Int): Boolean {   // the rest after element i can be danced from where c ends
            val after = feas[i + 1] ?: return true
            return c.endFree.his.any { l -> c.endFree.hers.any { f -> Triple(c.endState, l, f) in after } }
        }
        fun pinned(c: Element, item: SeqItem) = (item.end == null || c.endState == item.end) && (item.free == null || c.free == item.free)
        for (i in sequence.indices.reversed()) {
            val ok = HashSet<Triple<String, Char, Char>>()
            for (c in data.variants(sequence[i].name)) if (pinned(c, sequence[i]) && keeps(c, i))
                for (l in c.mayBegin.his) for (f in c.mayBegin.hers) ok.add(Triple(c.startState, l, f))
            feas[i] = ok
        }
        if (begin == null && sequence.isNotEmpty()) {   // with whose feet it begins, when nobody says
            val his = state0.leaderFree; val not = otherFoot(his)
            listOf(Free(his), Free(not), Free(his, his), Free(not, not)).firstOrNull { Triple(startState, it.his[0], it.hers[0]) in feas[0]!! }?.let { free = it }
        }
        val startFree = free
        for ((i, item) in sequence.withIndex()) {
            val cs = data.candidates(item.name, state, free)
            val csP = cs.filter { pinned(it, item) }
            val where = " (element ${i + 1} of ${sequence.size})"
            if (cs.isNotEmpty() && csP.isEmpty()) { errors.add("no '${item.name}' from $state ending in ${item.end}$where"); break }
            val elem = csP.firstOrNull { keeps(it, i) } ?: csP.firstOrNull()
            if (elem == null) {
                val other = data.variants(item.name).firstOrNull { it.startState == state }
                errors.add(if (other != null) "'${item.name}' from $state begins with ${feetWords(other.mayBegin)}, but ${feetWords(free)} are free here$where"
                           else "no '${item.name}' starting from $state$where")
                break
            }
            add(elem, item, false)
        }
        // the feet that began it are free again
        val opens = first?.mayBegin ?: startFree
        fun back(): Boolean = listOf('L', 'F').all { d -> free[d].any { it in (if (opens[d].length == 2) opens else startFree)[d] } }
        // pad only a piece that ends where it started; one that ends elsewhere restarts from its start, unpadded (user 2026-10-25)
        if (padToLoop && errors.isEmpty() && sequence.isNotEmpty() && state == startState) {
            var fillers = 0
            // only until the free feet are back (user 2026-10-19: a rock step played alone stays a rock step)
            while (!back() && fillers < 4) {
                val cs = data.candidates(FILLER, state, free)
                val elem = cs.firstOrNull { it.endState == state } ?: cs.firstOrNull()   // one that stays in this state, so the loop closes
                if (elem == null) break   // no filler for this condition: it plays unpadded, not an error
                add(elem, null, true)
                fillers++
            }
        }
        steps.sortWith(compareBy({ it.t }, { it.dancer }))
        return Composed(steps, elements, state0.feet, state0.hands, startState, startFree, state, free, t, errors,
            closes = errors.isEmpty() && t > 0 && state == startState && back())
    }
}
