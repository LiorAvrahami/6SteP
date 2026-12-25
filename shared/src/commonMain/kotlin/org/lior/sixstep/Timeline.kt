package org.lior.sixstep

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.round
import kotlin.math.sin

/** A foot's curved path through the anchors the user set in the editor: a Catmull-Rom spline through the points (start,
 *  anchors, landing), the ends duplicated, walked by length so the foot moves evenly. The same algorithm as model.curve_at
 *  (Python) and curveAt (the editor). */
object Curve {
    const val SEG = 16
    fun samples(pts: List<Pair<Double, Double>>): List<Pair<Double, Double>> {
        val n = pts.size
        if (n <= 2) return pts
        val out = ArrayList<Pair<Double, Double>>()
        for (i in 0 until n - 1) {
            val p0 = pts[maxOf(i - 1, 0)]; val p1 = pts[i]; val p2 = pts[i + 1]; val p3 = pts[minOf(i + 2, n - 1)]
            for (k in (if (i == 0) 0 else 1)..SEG) {
                val t = k.toDouble() / SEG
                fun cr(a0: Double, a1: Double, a2: Double, a3: Double) = 0.5 * (2 * a1 + (-a0 + a2) * t + (2 * a0 - 5 * a1 + 4 * a2 - a3) * t * t + (-a0 + 3 * a1 - 3 * a2 + a3) * t * t * t)
                out.add(Pair(cr(p0.first, p1.first, p2.first, p3.first), cr(p0.second, p1.second, p2.second, p3.second)))
            }
        }
        return out
    }
    fun at(pts: List<Pair<Double, Double>>, f: Double): Pair<Double, Double> {
        if (pts.size == 2) return Pair(pts[0].first + (pts[1].first - pts[0].first) * f, pts[0].second + (pts[1].second - pts[0].second) * f)
        val s = samples(pts)
        val seg = DoubleArray(s.size - 1) { k -> hypot(s[k + 1].first - s[k].first, s[k + 1].second - s[k].second) }
        val total = seg.sum()
        if (total <= 1e-9) return s.last()
        val want = f.coerceIn(0.0, 1.0) * total; var run = 0.0
        for (k in seg.indices) {
            if (run + seg[k] >= want) {
                val u = if (seg[k] > 1e-12) (want - run) / seg[k] else 0.0
                return Pair(s[k].first + (s[k + 1].first - s[k].first) * u, s[k].second + (s[k + 1].second - s[k].second) * u)
            }
            run += seg[k]
        }
        return s.last()
    }
}

/** What a foot does at an instant that is not a step (Timeline.actsAt), for the drawing: a kick (a jump too), `lift` of the way
 *  up (0 on the floor, 1 up), its outline `line` plain; or a touch, whose sign is `touch` strong (0 gone, 1 plain), with a
 *  ring that has spread `ring` of its way from the ball of the foot (0 .. 1) just after the tap, or null. A kick out of a
 *  touch keeps the outline (`line` 1) while the touch's dot fades (`touch`). */
data class FootAct(val kind: Kind, val lift: Double = 0.0, val touch: Double = 0.0, val ring: Double? = null, val line: Double = lift) {
    /** as a still picture shows it: no ring, which only means something while it moves */
    fun still() = if (ring == null) this else copy(ring = null)
}

/** Where every foot is and how much weight it carries at any beat (render.py's build_tracks, the editor's timeline): a foot
 *  lands on its count, its weight ramps up over the next 0.3 beat while the other foot's ramps down, and a foot travels only
 *  while its weight is zero. A touch and a kick land on their count like a step, and take no weight. Two steps of a dancer
 *  on one count are a jump: both feet are in the air for JUMP beats at most, and share the weight after it.
 *  What lands together settles together, by the dancer whose next step comes sooner: so there is an instant after every
 *  count at which both stand (the pictures of the stops).
 *  Before the first step a dancer stands in the neutral stance with the weight on both feet; the weight moves onto the foot
 *  that stays over SHIFT beats, ending as the first foot leaves (user 2026-10-19), and so it does after a jump. */
class Timeline(val composed: Composed, val swing: Double) {
    companion object {
        const val RAMP = 0.3
        const val RAMP_FRACTION = 0.45
        const val SHIFT = 0.3
        const val SHIFT_FRACTION = 0.2   // at most this fraction of the gap between the dancer's landings (after a jump)
        const val TRAVEL = 1.7           // the longest a foot is on its way: after a hold it waits where it is until then
        const val JUMP = 0.6             // the longest a jump is in the air, and the first foot of the dance on its way
        const val JUMP_LIFT = 0.6        // how high the feet are in the middle of a jump, of a kick's height
        const val KICK_DIP = 0.5      // between two kicks of one leg in a row it comes down this much
        const val TOUCH_FADE = 0.35   // a foot that leaves its touch has lost the touch's sign after this part of its way
        const val RING_BEATS = 0.5    // how long the ring of a tap spreads
        const val FREE_TURN = 0.5     // the part of its way on which a leg that kicks or taps turns
        fun smoothstep(u0: Double): Double { val u = max(0.0, min(1.0, u0)); return u * u * (3 - 2 * u) }
        /** how much of its turn a foot has done after part u of its way (render.turned): a leg swings out straight, so on the way into
         *  a kick or a touch the foot turns near the standing one and then goes out; out of a kick it comes back straight and turns at the end */
        fun turned(u: Double, was: Kind?, next: Kind?): Double = when {
            was != Kind.KICK && (next == Kind.KICK || next == Kind.TOUCH) -> smoothstep(u / FREE_TURN)
            was == Kind.KICK && next != Kind.KICK -> smoothstep(1 - (1 - u) / FREE_TURN)
            else -> u
        }
        /** the instant of a landing as a key: two at the same beat are one, whatever the last digits of their times */
        private fun moment(t: Double): Double = round(t * 1e6) + 0.0
    }

    /** `jump`: the dancer's other foot lands with it; `both`: it shares the weight with the other foot, which stays where it is */
    class Landing(val tLand: Double, val tRelease: Double, val p: Placement, val via: List<Pair<Double, Double>> = emptyList(), val kind: Kind? = null, val jump: Boolean = false, val both: Boolean = false)
    class FootTrack(start: Placement) {
        val landings = ArrayList<Landing>().apply { add(Landing(-1e9, -1e9, start)) }
        private var cursor = 0
        private fun indexAt(t: Double): Int {
            // landings are sorted by time; start from the last answer, which is usually right or one off
            var i = cursor.coerceIn(0, landings.size - 1)
            while (i > 0 && landings[i].tLand > t) i--
            while (i + 1 < landings.size && landings[i + 1].tLand <= t) i++
            cursor = i
            return i
        }
        fun placementAt(t: Double): Placement {
            val i = indexAt(t)
            val cur = landings[i]
            if (i + 1 < landings.size) {
                val nx = landings[i + 1]
                if (t >= nx.tRelease && t < nx.tLand) {
                    val u = smoothstep((t - nx.tRelease) / max(1e-6, nx.tLand - nx.tRelease))
                    val h = cur.p.h + (nx.p.h - cur.p.h) * turned(u, cur.kind, nx.kind)   // the raw difference: the stored winding chooses the way round
                    if (nx.via.isEmpty()) return Placement(cur.p.x + (nx.p.x - cur.p.x) * u, cur.p.y + (nx.p.y - cur.p.y) * u, h)
                    val pts = ArrayList<Pair<Double, Double>>(); pts.add(Pair(cur.p.x, cur.p.y)); pts.addAll(nx.via); pts.add(Pair(nx.p.x, nx.p.y))
                    val q = Curve.at(pts, u)
                    return Placement(q.first, q.second, h)
                }
            }
            return cur.p
        }
        /** what the foot shows at beat t besides its place and its weight (render.py's act_at, the editor's actAt), or null */
        fun actAt(t: Double): FootAct? {
            val i = indexAt(t)
            val cur = landings[i]
            val nx = landings.getOrNull(i + 1)?.takeIf { t >= it.tRelease }   // the landing it is on its way to
            val u = if (nx != null) (t - nx.tRelease) / max(1e-6, nx.tLand - nx.tRelease) else 0.0
            val touched = cur.kind == Kind.TOUCH; val kicked = cur.kind == Kind.KICK
            val mark = if (nx != null) 1 - smoothstep(u / TOUCH_FADE) else 1.0
            fun air(lift: Double, line: Double) = FootAct(Kind.KICK, lift, if (touched) mark else 0.0, null, if (touched) line else lift)
            if (nx != null && nx.jump && !kicked) {   // both feet are off the floor: drawn as a low kick is
                val lift = JUMP_LIFT * sin(PI * u)
                if (lift > 0.001) return air(lift, max(lift, mark))
            }
            if (kicked || nx?.kind == Kind.KICK) {
                val lift = when {
                    nx == null -> 1.0
                    kicked && nx.kind == Kind.KICK -> 1 - KICK_DIP * sin(PI * u)
                    kicked -> 1 - smoothstep(u)
                    else -> smoothstep(u)
                }
                if (lift > 0.001) return air(lift, 1.0)
            }
            if (touched) return FootAct(Kind.TOUCH, touch = mark, ring = if (t - cur.tLand < RING_BEATS) (t - cur.tLand) / RING_BEATS else null)
            // a step where the foot touched: the sign goes as the weight comes
            if (i > 0 && cur.kind == null && !cur.jump && landings[i - 1].kind == Kind.TOUCH && cur.tRelease >= cur.tLand && t - cur.tLand < RAMP)
                return FootAct(Kind.TOUCH, touch = 1 - smoothstep((t - cur.tLand) / RAMP))
            return null
        }
        /** the landing in force at beat t (the last one at or before t) and the one after it */
        fun around(t: Double): Pair<Landing, Landing?> {
            val i = indexAt(t)
            return Pair(landings[i], landings.getOrNull(i + 1))
        }
    }
    /** the weight on its way between two beats: how much of it each foot carries afterwards (none of them in a jump) */
    class Shift(val from: Double, val to: Double, val left: Double, val right: Double)
    class DancerTracks(val tracks: Map<Char, FootTrack>, val shifts: List<Shift>)

    val dancers: Map<Char, DancerTracks>
    val length: Double get() = composed.length
    private val elementStarts: DoubleArray = composed.elements.map { it.start }.toDoubleArray()
    private val firstStep: Double = composed.steps.minOfOrNull { it.t } ?: 0.0
    /** How long a landing takes to settle, by its moment: the weight moves onto a step for that long, and only then the next foot
     *  leaves. What lands together settles together, by the dancer whose next step comes sooner. */
    private val settles = HashMap<Double, Double>()

    init {
        // each dancer's steps by the moment they land: one, or two (a jump)
        val rows = listOf('L', 'F').associateWith { d ->
            val groups = ArrayList<ArrayList<CStep>>()
            for (s in composed.steps) if (s.dancer == d) {
                if (groups.isNotEmpty() && abs(groups.last()[0].t - s.t) < 1e-6) groups.last().add(s) else groups.add(arrayListOf(s))
            }
            groups
        }
        for (mine in rows.values) for ((i, g) in mine.withIndex()) {
            val k = moment(g[0].t); val gap = if (i + 1 < mine.size) mine[i + 1][0].t - g[0].t else 2.0
            settles[k] = min(settles[k] ?: RAMP, RAMP_FRACTION * gap)
        }
        dancers = rows.mapValues { (d, landings) ->
            val tracks = mapOf('L' to FootTrack(composed.start["$d.L"] ?: Placement(0.0, 0.0, 0.0)), 'R' to FootTrack(composed.start["$d.R"] ?: Placement(20.0, 0.0, 0.0)))
            val shifts = ArrayList<Shift>()
            var left = 0.5; var right = 0.5          // the weight on each foot: at first the neutral stance
            var was = Double.NaN; var settle = 0.0   // the landing before, and how long it took to settle
            for (g in landings) {
                val t = g[0].t; val moving = g.map { it.foot }.toSet(); val lands = g.filter { it.kind == null }.map { it.foot }.toSet()
                val jump = lands.size == 2; val opening = was.isNaN()
                val under = if (g.any { it.both }) setOf('L', 'R') else lands   // the feet that carry the dancer afterwards
                // a foot leaves once the landing before it has settled; one that carries weight first gives it to the other
                val loaded = moving.any { (if (it == 'L') left else right) > 0 }
                val shift = when { opening -> SHIFT; loaded -> min(SHIFT, SHIFT_FRACTION * (t - was)); else -> 0.0 }
                val release = if (opening) t - JUMP else max(was + settle + shift, t - (if (moving.size == 2) JUMP else TRAVEL))
                var leaves = t
                for (s in g) {
                    val track = tracks[s.foot]!!; val prev = track.landings.last()
                    // set down where it stands: no travel (a kick or a jump on the spot does go up and down)
                    val still = hypot(prev.p.x - s.x, prev.p.y - s.y) < 0.5 && abs(prev.p.h - s.heading) < 0.5 && !jump && s.kind != Kind.KICK && prev.kind != Kind.KICK
                    val away = if (still) t else min(release, t)
                    track.landings.add(Landing(t, away, Placement(s.x, s.y, s.heading), s.via, s.kind, jump && s.kind == null, s.both && !jump)); leaves = min(leaves, away)
                }
                if (loaded) {   // onto the foot that stays
                    left = if ('L' in moving) 0.0 else 1.0; right = if ('R' in moving) 0.0 else 1.0
                    shifts.add(Shift(leaves - shift, leaves, left, right))
                }
                was = t; settle = settles[moment(t)]!!
                if (lands.isNotEmpty()) {
                    left = if ('L' in under) 1.0 / under.size else 0.0; right = if ('R' in under) 1.0 / under.size else 0.0
                    shifts.add(Shift(t, t + settle, left, right))
                }
            }
            DancerTracks(tracks, shifts)
        }
    }

    fun placement(d: Char, foot: Char, t: Double): Placement = dancers[d]!!.tracks[foot]!!.placementAt(t)

    fun weights(d: Char, t: Double): Map<Char, Double> {
        var left = 0.5; var right = 0.5
        for (s in dancers[d]!!.shifts) {
            if (t < s.from) break
            val u = smoothstep((t - s.from) / max(1e-6, s.to - s.from))
            left += (s.left - left) * u; right += (s.right - right) * u
        }
        return mapOf('L' to left, 'R' to right)
    }

    /** the instant just after whatever landed at t has settled, the weight on it if it takes it */
    fun settledAfter(t: Double): Double {
        if (t < firstStep - 1e-6) return t   // the neutral stance before the first step: shown as it is
        return t + (settles[moment(t)] ?: RAMP) + 1e-6
    }

    fun handsAt(t: Double): List<String> {
        var h = composed.startHands
        for (s in composed.steps) { if (s.t <= t) h = s.hands else break }
        return h
    }

    fun elementIndexAt(t: Double): Int {
        var i = -1
        for (k in elementStarts.indices) if (elementStarts[k] <= t) i = k else break
        if (i < 0) return -1
        val e = composed.elements[i]
        return if (t < e.start + e.beats) i else -1
    }
    fun elementAt(t: Double): CElement? { val i = elementIndexAt(t); return if (i < 0) null else composed.elements[i] }

    /** The musical count being danced: the element's own numbering; "&" only where a step exists. */
    fun countLabel(t: Double): String {
        val k = elementIndexAt(t); if (k < 0) return ""
        val e = composed.elements[k]
        val counts = composed.steps.filter { it.element == k }.map { it.count }
        if (counts.isEmpty()) return ""
        val base = counts.first().trimEnd('&').toInt()
        val rel = t - e.start
        val n = base + floor(rel).toInt()
        val frac = rel - floor(rel)
        return if (frac >= (e.and ?: swing) - 0.02 && counts.contains("$n&")) "$n&" else "$n"
    }

    /** The distinct beat instants (counts and swung "&"s) of the whole timeline, in order: the stops of the exploration view. */
    fun beatInstants(): List<Double> = composed.steps.map { it.t }.distinct().sorted()

    /** All feet at an instant: key "L.L" etc. */
    fun feetAt(t: Double): Map<String, Placement> {
        val m = LinkedHashMap<String, Placement>()
        for (d in listOf('L', 'F')) for (f in listOf('L', 'R')) m["$d.$f"] = placement(d, f, t)
        return m
    }

    /** the feet that touch or kick at an instant: key "L.L" etc.; the others are not in it */
    fun actsAt(t: Double): Map<String, FootAct> {
        val m = LinkedHashMap<String, FootAct>()
        for ((d, dt) in dancers) for ((f, track) in dt.tracks) track.actAt(t)?.let { m["$d.$f"] = it }
        return m
    }

    /** what each dancer does on the count that lands at t other than a step, in the app's words: a touch, a kick, a jump, a stand on both feet */
    fun wordsAt(t: Double): Map<Char, String> {
        val m = LinkedHashMap<Char, String>()
        for (d in listOf('L', 'F')) for (track in dancers[d]!!.tracks.values) {
            val l = track.around(t + 1e-6).first   // (a hair later: the same beat can be a rounding error earlier in a later round of a loop)
            if (abs(l.tLand - t) < 1e-6) Texts.act(l.kind, l.jump, l.both)?.let { m[d] = it }
        }
        return m
    }
}
