package org.lior.sixstep

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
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

/** What a foot does at an instant that is not a step (Timeline.actsAt), for the drawing: a kick, `lift` of the way up (0 on
 *  the floor, 1 up); or a touch, whose sign is `touch` strong (0 gone, 1 plain), with a ring that has spread `ring` of its
 *  way from the ball of the foot (0 .. 1) just after the tap, or null. */
data class FootAct(val kind: Kind, val lift: Double = 0.0, val touch: Double = 0.0, val ring: Double? = null) {
    /** as a still picture shows it: no ring, which only means something while it moves */
    fun still() = if (ring == null) this else copy(ring = null)
}

/** Where every foot is and how much weight it carries at any beat: a foot lands on its count, its weight ramps up over
 *  the next 0.3 beat while the other foot's ramps down, and a foot travels only while its weight is zero. A touch and a
 *  kick land on their count like a step, and take no weight.
 *  Before the first step a dancer stands in the neutral stance with the weight on both feet; the weight moves onto the foot
 *  that stays over SHIFT beats, ending as the first foot leaves (user 2026-10-19). */
class Timeline(val composed: Composed, val swing: Double) {
    companion object {
        const val RAMP = 0.3
        const val RAMP_FRACTION = 0.45
        const val SHIFT = 0.3
        const val KICK_DIP = 0.5      // between two kicks of one leg in a row it comes down this much
        const val TOUCH_FADE = 0.35   // a foot that leaves its touch has lost the touch's sign after this part of its way
        const val RING_BEATS = 0.5    // how long the ring of a tap spreads
        fun smoothstep(u0: Double): Double { val u = max(0.0, min(1.0, u0)); return u * u * (3 - 2 * u) }
    }

    class Landing(val tLand: Double, val tRelease: Double, val p: Placement, val via: List<Pair<Double, Double>> = emptyList(), val kind: Kind? = null)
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
                    val dh = nx.p.h - cur.p.h   // the raw difference: the stored winding chooses the way round
                    if (nx.via.isEmpty()) return Placement(cur.p.x + (nx.p.x - cur.p.x) * u, cur.p.y + (nx.p.y - cur.p.y) * u, cur.p.h + dh * u)
                    val pts = ArrayList<Pair<Double, Double>>(); pts.add(Pair(cur.p.x, cur.p.y)); pts.addAll(nx.via); pts.add(Pair(nx.p.x, nx.p.y))
                    val q = Curve.at(pts, u)
                    return Placement(q.first, q.second, cur.p.h + dh * u)
                }
            }
            return cur.p
        }
        /** what the foot shows at beat t besides its place and its weight (render.py's act_at, the editor's actAt), or null */
        fun actAt(t: Double): FootAct? {
            val i = indexAt(t)
            val cur = landings[i]; val nx = landings.getOrNull(i + 1)
            val going = nx != null && t >= nx.tRelease
            val u = if (nx != null && going) (t - nx.tRelease) / max(1e-6, nx.tLand - nx.tRelease) else 0.0
            val toKick = going && nx?.kind == Kind.KICK
            if (cur.kind == Kind.KICK || toKick) {
                val lift = when {
                    !going -> 1.0
                    cur.kind == Kind.KICK && toKick -> 1 - KICK_DIP * sin(PI * u)
                    cur.kind == Kind.KICK -> 1 - smoothstep(u)
                    else -> smoothstep(u)
                }
                if (lift > 0.001) return FootAct(Kind.KICK, lift = lift)
            }
            if (cur.kind == Kind.TOUCH) return FootAct(Kind.TOUCH, touch = if (going) 1 - smoothstep(u / TOUCH_FADE) else 1.0,
                ring = if (t - cur.tLand < RING_BEATS) (t - cur.tLand) / RING_BEATS else null)
            // a step where the foot touched: the sign goes as the weight comes
            if (i > 0 && cur.kind == null && landings[i - 1].kind == Kind.TOUCH && cur.tRelease >= cur.tLand && t - cur.tLand < RAMP)
                return FootAct(Kind.TOUCH, touch = 1 - smoothstep((t - cur.tLand) / RAMP))
            return null
        }
        /** the landing in force at beat t (the last one at or before t) and the one after it */
        fun around(t: Double): Pair<Landing, Landing?> {
            val i = indexAt(t)
            return Pair(landings[i], landings.getOrNull(i + 1))
        }
    }
    /** w0: the foot that carries the weight when the first foot leaves (the other one); shiftEnd: that moment. `settles`: every
     *  landing and how long it takes to settle; `ramps`: those of them that take the weight, with their foot */
    class DancerTracks(val tracks: Map<Char, FootTrack>, val ramps: List<Triple<Double, Double, Char>>, val w0: Char, val shiftEnd: Double, val settles: List<Pair<Double, Double>>)

    val dancers: Map<Char, DancerTracks>
    val length: Double get() = composed.length
    private val elementStarts: DoubleArray = composed.elements.map { it.start }.toDoubleArray()
    private val firstStep: Double = composed.steps.minOfOrNull { it.t } ?: 0.0

    init {
        val m = HashMap<Char, DancerTracks>()
        for (d in listOf('L', 'F')) {
            val ds = composed.steps.filter { it.dancer == d }
            val tr = mapOf('L' to FootTrack(composed.start["$d.L"] ?: Placement(0.0, 0.0, 0.0)), 'R' to FootTrack(composed.start["$d.R"] ?: Placement(20.0, 0.0, 0.0)))
            // every landing takes this long to settle: the weight moves onto a step (not onto a touch or a kick) for that
            // long, and only then the next foot leaves
            val settles = ds.mapIndexed { i, s ->
                val nxt = if (i + 1 < ds.size) ds[i + 1].t else s.t + 2.0
                Pair(s.t, min(RAMP, RAMP_FRACTION * (nxt - s.t)))
            }
            val ramps = ds.indices.filter { ds[it].kind == null }.map { Triple(ds[it].t, settles[it].second, ds[it].foot) }
            ds.forEachIndexed { i, s ->
                var release = if (i == 0) s.t - 0.6 else settles[i - 1].first + settles[i - 1].second
                val track = tr[s.foot]!!
                val was = track.landings.last(); val prev = was.p
                if (hypot(prev.x - s.x, prev.y - s.y) < 0.5 && abs(prev.h - s.heading) < 0.5
                    && s.kind != Kind.KICK && was.kind != Kind.KICK) release = s.t   // a kick on the spot does go up and down
                track.landings.add(Landing(s.t, min(release, s.t), Placement(s.x, s.y, s.heading), s.via, s.kind))
            }
            val first = ds.firstOrNull()
            val w0 = if (first == null) (if (d == 'L') 'R' else 'L') else if (first.foot == 'L') 'R' else 'L'
            val shiftEnd = if (first == null) -1e9 else tr[first.foot]!!.landings[1].tRelease
            m[d] = DancerTracks(tr, ramps, w0, shiftEnd, settles)
        }
        dancers = m
    }

    fun placement(d: Char, foot: Char, t: Double): Placement = dancers[d]!!.tracks[foot]!!.placementAt(t)

    fun weights(d: Char, t: Double): Map<Char, Double> {
        val dt = dancers[d]!!
        val w = hashMapOf('L' to 0.0, 'R' to 0.0); w[dt.w0] = 1.0
        if (t < dt.shiftEnd) {
            val u = smoothstep((t - (dt.shiftEnd - SHIFT)) / SHIFT); val other = if (dt.w0 == 'L') 'R' else 'L'
            w[dt.w0] = 0.5 + 0.5 * u; w[other] = 0.5 - 0.5 * u
            return w
        }
        for ((tl, ramp, foot) in dt.ramps) {
            if (t < tl) break
            val u = smoothstep((t - tl) / max(1e-6, ramp))
            val other = if (foot == 'L') 'R' else 'L'
            if (u >= 1) { w[foot] = 1.0; w[other] = 0.0 } else { w[foot] = max(w[foot]!!, u); w[other] = min(w[other]!!, 1 - u) }
        }
        return w
    }

    /** the instant just after whatever landed at t has settled, the weight on it if it takes it (the longest of the landings at t) */
    fun settledAfter(t: Double): Double {
        if (t < firstStep - 1e-6) return t   // the neutral stance before the first step: shown as it is
        var r = 0.0
        for (d in dancers.values) for ((tl, settle) in d.settles) if (abs(tl - t) < 1e-6) r = max(r, settle)
        return t + (if (r > 0) r else RAMP) + 1e-6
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
        return if (frac >= swing - 0.02 && counts.contains("$n&")) "$n&" else "$n"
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

    /** what each dancer does on the count that lands at t instead of stepping: nothing of a dancer who steps */
    fun kindsAt(t: Double): Map<Char, Kind> {
        val m = LinkedHashMap<Char, Kind>()
        for (d in listOf('L', 'F')) for (track in dancers[d]!!.tracks.values) {
            val l = track.around(t).first
            if (abs(l.tLand - t) < 1e-6 && l.kind != null) m[d] = l.kind
        }
        return m
    }
}
