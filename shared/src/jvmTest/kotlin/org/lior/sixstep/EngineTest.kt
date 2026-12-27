package org.lior.sixstep

import java.io.File
import kotlin.math.abs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue
import kotlin.test.fail

/** The engine on the data the app ships (read from the Android app's assets). Always: everything shipped can be danced.
 *  With SIXSTEP_FIXTURE (written by tools/check_engine.py from the Python model): the same steps, at the same times and
 *  places, as the Python model makes. */
class EngineTest {
    private val assets = File("../app/src/main/assets/dance")
    private val data = DanceData.parse(File(assets, "skeletons.json").readText())
    private val store = CompositionStore(File(assets, "compositions.json").readText())
    private val swing = 0.67
    /** the courses, each with its own data (2026-12-25); `data` and `store` above are the main one's, the user's first */
    private val courses = Courses.parse(File(assets, "courses.json").readText())
    private fun dataOf(c: Course) = DanceData.parse(File(assets.parentFile, c.skeletons).readText())
    private fun storeOf(c: Course) = CompositionStore(File(assets.parentFile, c.compositions).readText())

    @Test fun everyShippedCompositionCanBeDanced() {
        for (course in courses.all) {
            val data = dataOf(course); val store = storeOf(course)
            assertTrue(store.compositions.isNotEmpty(), "${course.name}: no compositions were read")
            for (c in store.compositions) {
                val r = Composer.compose(data, store.sequence(c), c.startState, swing)
                assertTrue(r.errors.isEmpty(), "${c.name}: ${r.errors}")
                assertTrue(r.length > 0, "${c.name} is empty")
                val t = Timeline(r, swing)
                val stops = stopsOf(t)
                assertTrue(stops.size > 2, "${c.name} has no stops")
                assertEquals(stops.size, cellsOf(t, stops, "start").size)
            }
        }
    }

    @Test fun theDailyExerciseAndTheQuickRecapAreThere() {
        for (course in courses.all) {
            val store = storeOf(course)
            val d = store.daily() ?: fail("${course.name}: no daily exercise")
            assertTrue(d.name.contains("exercise", ignoreCase = true), "${course.name}: the daily exercise is '${d.name}'")
            assertTrue(store.find(CompositionStore.QUICK_RECAP) != null, "${course.name}: no quick recap")
        }
    }

    /** 2026-12-25: in the Charleston the leg swings back half way between two beats, whatever the music's swing; a triple step keeps the swing */
    @Test fun anElementMaySayWhereItsAndFalls() {
        fun el(name: String, more: String) = """{"name": "$name", "start_state": "side", "end_state": "side", "beats": 2, $more "winding": true, "steps": [
            {"count": "1", "dancer": "L", "foot": "L", "x": 0, "y": 0, "heading": 0}, {"count": "1", "dancer": "F", "foot": "R", "x": 54, "y": 0, "heading": 0},
            {"count": "1&", "dancer": "L", "foot": "R", "x": 20, "y": -32, "heading": 0, "kind": "kick"}, {"count": "1&", "dancer": "F", "foot": "L", "x": 34, "y": -32, "heading": 0, "kind": "kick"},
            {"count": "2", "dancer": "L", "foot": "R", "x": 20, "y": 0, "heading": 0}, {"count": "2", "dancer": "F", "foot": "L", "x": 34, "y": 0, "heading": 0}]}"""
        val side = """{"side": {"feet": {"L.L": [0, 0, 0], "L.R": [20, 0, 0], "F.L": [34, 0, 0], "F.R": [54, 0, 0]}, "leader_free": "L", "hands": []}}"""
        val d = DanceData.parse("{\"states\": $side, \"elements\": [${el("swung", "")}, ${el("even", "\"and\": 0.5,")}]}")
        val c = Composer.compose(d, listOf("swung", "even").map { SeqItem(it, null, null, 0, true, it, null, null) }, "side", swing)
        assertEquals(emptyList(), c.errors)
        assertEquals(listOf(swing, 2.5), c.steps.filter { it.count == "1&" && it.dancer == 'L' }.map { it.t })
        val t = Timeline(c, swing)
        assertEquals(listOf("1", "1&", "1&", "2"), listOf(2.4, 2.5, 2.9, 3.0).map { t.countLabel(it) }); assertEquals(listOf("1", "1&"), listOf(0.5, 0.7).map { t.countLabel(it) })
    }

    /** the user, 2026-12-25: "it's best to have separation between the courses" */
    @Test fun theCoursesAreApart() {
        assertEquals(listOf("Charleston", "Lindy Hop", "Lindy Hop course 2"), courses.all.map { it.name }, "the menu, in the user's order")
        assertEquals("Lindy Hop", courses.main.name, "the app starts with the user's first course")
        assertEquals(courses.main, courses.find(null)); assertEquals(courses.main, courses.find("a course that is gone"))
        assertEquals("Charleston", courses.find("charleston").name)
        assertEquals("dance/skeletons.json", courses.main.skeletons, "whose files keep their names"); assertEquals("dance/compositions.json", courses.main.compositions)
        // the first course has nothing of the others, and its Elements list is the user's own (2026-11-16)
        assertTrue(data.elements.none { it.draft || it.borrowed } && store.compositions.none { it.draft })
        val first = ExploreModel(data, store, courses.main)
        assertEquals(listOf("rock triple triple", "side to side", "follower underarm and back", "follower underarm pass", "rock back cutoff", "lead underarm pass", "circle",
            "follower underarm to arrow", "underarm circle", "send out and bring back", "yoyo", "tak turn"), first.elements.map { it.name.lowercase() })
        assertEquals(listOf("facing" to "facing"), first.elements[3].versions.map { it.startState to it.endState }, "the pass that stays face to face")
        assertTrue(first.blocks.any { it.name == "rock step" } && first.blocks.any { it.name == "follower underarm pass" })
        assertEquals("side → side · left foot free", first.elements[6].versions[0].line)
        assertEquals("explore_version_element_Circle", first.elements[6].key, "the versions chosen before there were courses are still remembered")
        for (course in courses.all) if (!course.main) {
            val data = dataOf(course); val ex = ExploreModel(data, storeOf(course), course)
            // every element of the course has its row among the elements; what it borrows from another course has not, nor has a single step of one beat
            val own = data.elements.filter { !it.borrowed && it.beats > 1 }; val picks = course.picks
            val blocks = ex.blocks.sumOf { r -> r.versions.count { it.piece.kind == Piece.ELEMENT } }
            if (picks == null) {
                assertEquals(own.map { it.name }.distinct(), ex.elements.map { it.name }, course.name)
                assertEquals(own.size, ex.elements.sumOf { it.versions.size }, "${course.name}: every version")
                assertEquals(data.elements.size - own.size, blocks, "${course.name}: borrowed ones and single steps are building blocks")
            } else {   // the figures the user chose, in the order of the classes; what they are made of is a building block
                assertEquals(picks.map { it.name }, ex.elements.map { it.name }, course.name)
                assertEquals(data.elements.size, ex.elements.sumOf { it.versions.size } + blocks, "${course.name}: every version is in one of the two lists")
            }
            for (r in ex.elements + ex.compositions + ex.blocks) for (v in r.versions) assertEquals(v.draft, v.line.startsWith("draft · ") && v.foot.startsWith("draft · ") && v.footShort.startsWith("draft · "), "${r.name}: ${v.line}")
            for (r in ex.elements + ex.compositions + ex.blocks) assertTrue(r.key.startsWith("explore_version_${course.id}_"), "a choice of its own: ${r.key}")
        }
    }

    /** the user, 2026-12-25: "they do need to all be building blocks (all the legal transitions)": from each of the four places side by side a side to side
     *  leads into two others: both turn, or only the follower does. The user's figures are made of them, and start with the left
     *  foot free ("it will be easier"); every kick is on its beat: "in charleston there are rarely any &". */
    @Test fun theSideToSidesOfTheCharleston() {
        val course = courses.find("charleston"); val data = dataOf(course); val ex = ExploreModel(data, storeOf(course), course)
        val block = ex.blocks.first { it.name == "side to side" }; val four = listOf("side", "reversed_side", "reversed_hand_to_hand", "hand_to_hand")
        assertEquals(8, block.versions.size); assertTrue(block.versions.all { it.beats == 2.0 })
        for (p in four) assertEquals(2, block.versions.filter { it.startState == p }.map { it.endState }.distinct().size, "two ways on from $p")
        for (p in four) assertEquals(2, block.versions.count { it.endState == p }, "and two into it")
        // the two figures made of them that start hand to hand are called "hand to hand", in the annotations (the user, 2026-12-26) and everywhere (2026-12-27)
        assertTrue(ex.elements.none { it.name == "side to side" }, "the side to side itself is a building block only")
        assertEquals(listOf("hand_to_hand" to "hand_to_hand", "hand_to_hand" to "side"), ex.elements.first { it.name == "hand to hand" }.versions.map { it.startState to it.endState })
        for (e in data.elements) assertEquals(e.name == "boogie back forward", e.steps.any { it.count.endsWith("&") }, "${e.name}: only the boogie kicks between the beats")
        val on = { e: Element -> e.name == "kick throughs" && e.beats == 4 }      // the kick throughs that go on after the first one: see below
        for (row in ex.elements) for (e in data.elements.filter { it.name == row.name && it.beats > 2 && it.startState != "apart" }) assertEquals(if (on(e)) 'R' else 'L', e.leaderFreeStart, "${e.name} starts with his left foot")
        fun land(names: List<String>, start: String, free: Free, ends: List<String?>) = Composer.compose(data, names.zip(ends).map { (n, e) -> SeqItem(n, null, null, 0, true, n, e) }, start, swing, free)
            .let { c -> assertTrue(c.errors.isEmpty(), "$names: ${c.errors}"); c.steps.map { listOf(it.t, it.dancer, it.foot, kotlin.math.round(it.x) + 0.0, kotlin.math.round(it.y) + 0.0, kotlin.math.round(it.heading).mod(360.0) + 0.0, it.kind) } }
        /** the first beats of a figure are these building blocks in a row */
        fun begins(name: String, start: String, free: Free, end: String, vararg blocks: Pair<String, String>) {
            val parts = land(blocks.map { it.first }, start, free, blocks.map { it.second }); assertEquals(parts, land(listOf(name), start, free, listOf(end)).take(parts.size), "$name, $start to $end")
        }
        val sts = "side to side"; val hh = "hand to hand"
        begins("kick throughs", "side", Free('L'), "side", "touch step" to "side", sts to "reversed_side", sts to "side")
        begins("kick throughs", "side", Free('R'), "side", sts to "reversed_side", sts to "side")
        // "there shouldn't be a touch step between every two kick throughs" (the user, 2026-12-26): only the first of a row has one
        val row = Composer.compose(data, List(8) { SeqItem("kick throughs", null, null, 0, true, "kick throughs", null) }, "side", swing); assertTrue(row.errors.isEmpty())
        assertEquals(listOf(6) + List(7) { 4 }, row.elements.map { it.beats }); assertEquals(listOf(0.0), row.steps.filter { it.dancer == 'L' && it.kind == Kind.TOUCH }.map { it.t }, "one touch, on the first beat of all")
        begins(hh, "hand_to_hand", Free('L', 'L'), "hand_to_hand", sts to "reversed_hand_to_hand", sts to "hand_to_hand")
        begins(hh, "hand_to_hand", Free('L', 'L'), "side", sts to "reversed_hand_to_hand", sts to "side")
        // hand to hand: the leg with the weight is turned 30 degrees towards the partner, "the kick itself is still in the same direction" (the user, 2026-12-25)
        val round = Composer.compose(data, List(8) { SeqItem(hh, null, null, 0, true, hh, "hand_to_hand") }, "hand_to_hand", swing, Free('L', 'L'))
        assertEquals(setOf(30.0, 150.0, 210.0, 330.0), round.steps.filter { it.kind == null }.map { kotlin.math.round(it.heading).mod(360.0) }.toSet())
        assertEquals(setOf(0.0, 180.0), round.steps.filter { it.kind == Kind.KICK }.map { kotlin.math.round(it.heading).mod(360.0) }.toSet())
        val last = round.steps.last { it.dancer == 'L' && it.kind == null }; assertEquals(listOf(20.0, 0.0), listOf(last.x, last.y).map { kotlin.math.round(it * 100) / 100 + 0.0 }, "and they stay on their spot")
    }

    /** the user, 2026-12-26: "just as send out is counter clockwise, bring back is clockwise. basically this is very similar to bring back in lindyhop except
     *  there is no triple step (only 3 steps on 3 beats ...)" */
    @Test fun theBringBackTurnsBackTheWayTheSendOutCame() {
        for (course in listOf(courses.main, courses.find("charleston"))) {
            val c = Composer.compose(dataOf(course), listOf("send out", "bring back").map { SeqItem(it, null, null, 0, true, it, null) }, "side", swing); assertTrue(c.errors.isEmpty(), "${c.errors}")
            fun turns(k: Int, foot: Char) = c.steps.filter { it.dancer == 'F' && it.foot == foot }.let { s -> s.last { it.element == k }.heading - (s.lastOrNull { it.element < k }?.heading ?: 0.0) }
            for (foot in "LR") { assertTrue(turns(0, foot) < -90, "${course.name}: out, to the left: ${turns(0, foot)}"); assertTrue(turns(1, foot) > 90, "${course.name}: and back, to the right: ${turns(1, foot)}") }
        }
        val e = dataOf(courses.find("charleston")).elements.first { it.name == "bring back" }; assertEquals(3, e.beats)
        assertEquals(listOf("1 R touch", "2 R step", "3 L step"), e.steps.filter { it.dancer == 'F' }.map { "${it.count} ${it.foot} ${it.kind?.word ?: "step"}" })
    }

    /** the user, 2026-12-26: "in explore, basic Charleston, for a brief second the follower right leg goes up at first": from the start position every
     *  first move goes to its place, never away from it first; how a foot gets out from behind the other one is said by the figure before (Element.leave) */
    @Test fun fromTheStartPositionAFootGoesStraightToItsPlace() {
        val course = courses.find("charleston"); val data = dataOf(course); assertTrue(data.elements.any { it.leave.isNotEmpty() })
        for (e in data.elements) {
            val c = Composer.compose(data, listOf(SeqItem(e.name, null, null, 0, true, e.name, e.endState, e.free)), e.startState, swing, e.free); assertTrue(c.errors.isEmpty(), "${e.name}: ${c.errors}")
            val t = Timeline(c, swing)
            for (d in listOf('L', 'F')) {
                val s = c.steps.first { it.dancer == d }; val track = t.dancers[d]!!.tracks[s.foot]!!
                val far = (0..30).map { i -> track.placementAt(s.t - 0.6 + i * 0.02).let { kotlin.math.hypot(it.x - s.x, it.y - s.y) } }
                for ((was, now) in far.zipWithNext()) assertTrue(now <= was + 0.01, "${e.name} from ${e.startState}, $d: the ${s.foot} foot goes away from its place first")
            }
        }
    }

    /** the user, 2026-12-25: "daily exercise for charleston should be 3 minutes on 120 BPM ... start with basic step 5 times", "remove the breakaway and boogie
     *  from the daily exercise", "we have two compositions, daily exercise and quick recap" */
    @Test fun theCharlestonExerciseTakesThreeMinutes() {
        val course = courses.find("charleston"); val data = dataOf(course); val store = storeOf(course)
        val c = store.daily()!!; val r = Piece.find(data, store, Piece.COMPOSITION, c.name)!!.compose(data, swing)
        assertEquals(List(5) { "Basic Charleston" }, r.elements.take(5).map { it.name }); assertTrue(r.elements[5].name != "Basic Charleston", "the basic five times, then the others")
        assertEquals(3.0, r.length / 120, 0.1, "minutes at 120 beats a minute")
        val own = ExploreModel(data, store, course).elements.flatMap { row -> row.versions.map { Triple(row.name, it.startState, it.endState) } }.toSet()
        fun danced(x: Composed) = x.elements.map { Triple(it.name, it.startState, it.endState) }
        val out = setOf("break away", "boogie back forward"); assertEquals(own.filter { it.first !in out }.toSet(), danced(r).filter { it in own }.toSet(), "with every element in it but these two")
        assertEquals(listOf(c.name, CompositionStore.QUICK_RECAP), store.compositions.map { it.name })
        assertTrue(r.steps.none { it.count.endsWith("&") }, "and no &")
        val recap = store.find(CompositionStore.QUICK_RECAP)!!; val once = danced(Piece.find(data, store, Piece.COMPOSITION, recap.name)!!.compose(data, swing)).filter { it in own }
        assertEquals(own, once.toSet()); assertTrue(once.size - own.size <= 1, "and the quick recap has each of them once, but for a bridge: $once")
    }

    @Test fun everyElementAndBuildingBlockCanBeDanced() {
        for (course in courses.all) { val data = dataOf(course); val store = storeOf(course); for (name in data.names) for ((i, v) in data.variants(name).withIndex()) {
            val p = Piece.find(data, store, Piece.ELEMENT, name, i) ?: fail("no piece for $name #$i")
            val r = p.compose(data, swing)
            assertTrue(r.errors.isEmpty(), "${course.name}: $name from ${v.startState}: ${r.errors}")
        } }
        for (b in store.subs) {
            val p = Piece.find(data, store, Piece.BLOCK, b.name) ?: fail("no piece for the block ${b.name}")
            val r = p.compose(data, swing)
            // a building block that cannot be danced only loses its row in Explore (tools/make_assets.py warns): not a failure
            if (r.errors.isNotEmpty()) println("warning: the building block '${b.name}' cannot be danced: ${r.errors}")
        }
    }

    /** 2026-11-21: the "underarm bringback" became a version of the follower underarm pass (from face to face to side by
     *  side). The shipped compositions name it so; a composition that a phone kept from the time it had an editor may
     *  still say "underarm bringback", and must be danced as before. */
    @Test fun theUnderarmBringbackIsAFollowerUnderarmPassNow() {
        assertTrue(data.names.none { it == "underarm bringback" }, "the old name is gone from the elements")
        val back = data.candidates("follower underarm pass", "facing", Free('L'))
        assertEquals(listOf("facing", "side"), back.map { it.endState }, "from face to face: the pass that stays face to face first, then the one back to side by side")
        // an entry under the old name: the new element, ending side by side; quiet and repeated as it was written
        val e = Entry.parse("(underarm bringback x2)")
        assertEquals("follower underarm pass", e.name); assertEquals("side", e.end); assertEquals(2, e.times); assertTrue(e.quiet)
        assertEquals("(follower underarm pass x2 → side)", e.text())
        // a phone's own copy of the exercise, edited there long ago and still written the old way: the same dance
        val shipped = File(assets, "compositions.json").readText()
        assertTrue(shipped.contains("follower underarm pass → side") && !shipped.contains("(underarm bringback)"), "the shipped file names the pass")
        val old = shipped.replace("(follower underarm pass → side)", "(underarm bringback)").replace("\"follower underarm pass → side\"", "\"underarm bringback\"")
            .replace("\"repeat\": 1,", "\"repeat\": 1, \"edited\": true,")
        assertTrue(old.contains("(underarm bringback)") && old.contains("\"underarm bringback\""))
        val kept = CompositionStore(shipped, old)
        for (c in store.compositions) {
            val mine = kept.find(c.name) ?: fail("the phone's copy of ${c.name} is gone")
            assertTrue(mine.elements.any { it.contains("underarm bringback") } || c.elements.none { it.contains("→ side") }, "${c.name}: the phone's copy is the one in force")
            val a = Composer.compose(data, store.sequence(c), c.startState, swing)
            val b = Composer.compose(data, kept.sequence(mine), mine.startState, swing)
            assertTrue(b.errors.isEmpty(), "${c.name} written the old way: ${b.errors}")
            assertEquals(a.steps.size, b.steps.size, c.name)
            for (i in a.steps.indices) assertTrue(a.steps[i] == b.steps[i], "${c.name}: step $i differs: ${a.steps[i]} / ${b.steps[i]}")
            assertEquals(a.elements.map { it.name }, b.elements.map { it.name })
        }
    }

    /** 2026-11-21: "Rock Tripple Tripple facing" is a building block (it was listed with the compositions) */
    @Test fun theFacingRockTripleTripleIsABuildingBlock() {
        val name = "Rock Tripple Tripple facing"
        assertTrue(store.find(name) == null, "not a composition any more")
        val p = Piece.find(data, store, Piece.BLOCK, name) ?: fail("no building block $name")
        val r = p.compose(data, swing)
        assertTrue(r.errors.isEmpty(), "$name: ${r.errors}")
        assertEquals("facing", r.startState); assertEquals("facing", r.endState)
        assertEquals(listOf("rock step", "triple step", "triple step"), r.elements.map { it.name })
        // counted as a six-count is (the user had the two face-to-face triple steps renumbered on 2026-11-21: "fix it";
        // they were written 1, 1&, 2)
        val counts = ArrayList<String>()
        for (st in r.steps) if (st.dancer == 'L' && counts.lastOrNull() != st.count) counts.add(st.count)
        assertEquals(listOf("1", "2", "3", "3&", "4", "5", "5&", "6"), counts, "$name is counted")
        for (v in data.variants("triple step")) {
            val own = v.steps.filter { it.dancer == 'L' }.map { it.count }.distinct()
            assertTrue(own == listOf("3", "3&", "4") || own == listOf("5", "5&", "6"), "a triple step is counted 3 & 4 or 5 & 6: ${v.startState} → ${v.endState}, ${v.leaderFreeStart} free: $own")
        }
        val ex = ExploreModel(data, store, courses.main)
        assertTrue(ex.blocks.any { it.name == name }, "it is listed with the building blocks: ${ex.blocks.map { it.name }}")
        assertTrue(ex.compositions.none { it.name == name })
        assertTrue(ex.blocks.none { it.name == "underarm bringback" }, "and the underarm bringback has no row of its own")
        val pass = ex.blocks.firstOrNull { it.name == "follower underarm pass" } ?: fail("no row for the follower underarm pass among the building blocks")
        assertTrue(pass.versions.any { it.startState == "facing" && it.endState == "side" }, "the pass back to side by side is one of its versions: ${pass.versions.map { it.facing }}")
    }

    @Test fun theTracksAndTheirGridsRead() {
        val tracks = Track.parseAll(File(assets, "tracks.json").readText())
        assertTrue(tracks.isNotEmpty(), "no tracks")
        for (t in tracks) {
            val g = BeatGrid.parse(File(assets.parentFile, t.gridPath).readText())
            assertTrue(g.beats.size > 16 && g.bpm > 60, "${t.key}: a grid of ${g.beats.size} beats at ${g.bpm} BPM")
            assertTrue(t.variants.any { it.offset == 0 }, "${t.key} has no original tempo")
            for (v in t.variants) assertTrue(File(assets.parentFile, v.file).exists(), "${t.key}: ${v.file} is missing")
        }
    }

    // ------------------------------------------------------------------ touches and kicks (the Charleston, 2026-12-24)

    /** dance/editor/test/acts_ref.json: made-up elements with touches, kicks, jumps, held beats and both dancers on the same
     *  foot, and what the Python model and render.py make of them (make_acts_ref.py). The editor's test compares itself with
     *  the same file. */
    @Test fun touchesAndKicksMoveAsInThePythonModel() {
        val ref = Json.obj(File("../dance/editor/test/acts_ref.json").readText())
        val made = DanceData.parse(File("../dance/editor/test/acts_ref.json").readText())   // it has "states" and "elements" as skeletons.json has
        assertEquals(13, made.elements.size, "every element is read")
        val sw = ref.num("swing")
        val seqs = ref.arr("sequences")
        for (i in 0 until seqs.size) {
            val o = seqs.obj(i)
            val names = o.arr("elements").strings()
            val r = Composer.compose(made, names.map { SeqItem(it, null, null, 0, true, it) }, o.str("start_state"), sw)
            assertTrue(r.errors.isEmpty(), "$names: ${r.errors}")
            assertEquals(Free(o.str("start_free"), o.str("start_free_f")), r.startFree, "$names: the free feet at the start")
            assertEquals(Free(o.str("end_free"), o.str("end_free_f")), r.endFree, "$names: the free feet at the end")
            assertEquals(o.optBool("closes", false), r.closes, "$names: can it be danced again straight after itself")
            close(r.length, o.num("length"), "$names: length")
            val ps = o.arr("steps")
            assertEquals(ps.size, r.steps.size, "$names: steps")
            val mine = r.steps.associateBy { "${(it.t * 1e6).toLong()} ${it.dancer} ${it.foot}" }
            for (k in 0 until ps.size) {
                val b = ps.arr(k)
                val a = mine["${(b.num(0) * 1e6).toLong()} ${b.str(2)} ${b.str(3)}"] ?: fail("$names: no ${b.str(2)}.${b.str(3)} at beat ${b.num(0)}")
                close(a.x, b.num(4), "$names: x at ${a.t}", 2e-6); close(a.y, b.num(5), "$names: y at ${a.t}", 2e-6); close(a.heading, b.num(6), "$names: heading at ${a.t}", 2e-6)
                assertEquals(b.str(7), if (a.both) "both" else a.kind?.word ?: "", "$names: what the foot does at ${a.t}")
            }
            val t = Timeline(r, sw)
            val frames = o.arr("frames")
            for (k in 0 until frames.size) {
                val f = frames.obj(k); val b = f.num("b"); val at = "$names at beat $b"
                val acts = t.actsAt(b)
                for (d in listOf('L', 'F')) for (foot in listOf('L', 'R')) {
                    val e = f.arr("$d.$foot"); val p = t.placement(d, foot, b); val a = acts["$d.$foot"]
                    close(p.x, e.num(0), "$at: $d.$foot x", 1e-4); close(p.y, e.num(1), "$at: $d.$foot y", 1e-4); close(p.h, e.num(2), "$at: $d.$foot heading", 1e-4)
                    close(t.weights(d, b)[foot]!!, e.num(3), "$at: $d.$foot weight", 1e-4)
                    assertEquals(e.str(4), a?.kind?.word ?: "", "$at: $d.$foot does")
                    close(a?.lift ?: 0.0, e.num(5), "$at: $d.$foot lift", 1e-4); close(a?.touch ?: 0.0, e.num(6), "$at: $d.$foot touch", 1e-4)
                    close(a?.ring ?: -1.0, e.num(7), "$at: $d.$foot ring", 1e-4); close(a?.line ?: 0.0, e.num(8), "$at: $d.$foot outline", 1e-4)
                }
            }
        }
    }

    @Test fun aStripSaysWhichStepsAreTouchesAndKicks() {
        val made = DanceData.parse(File("../dance/editor/test/acts_ref.json").readText())
        val r = Composer.compose(made, listOf(SeqItem("test kicks", null, null, 0, true, "test kicks")), "side", swing)
        val t = Timeline(r, swing)
        val cells = cellsOf(t, stopsOf(t), Texts.START)
        assertEquals(listOf("start", "1", "2", "3 kick", "4", "5 kick", "6 kick", "7 kick", "7& kick", "8"), cells.map { it.words(small = false) })
        assertEquals(listOf("start", "1", "2", "3", "4", "5", "6", "7", "7&", "8"), cells.map { it.words(small = true) }, "the small pictures of the explore page have only the count")
        for (c in cells) {
            val kicks = c.what == "kick"
            assertEquals(if (kicks) 2 else 0, c.acts.values.count { it.kind == Kind.KICK && it.lift > 0.99 }, "${c.label}: one foot of each dancer is up when they kick, and none when they do not")
            assertTrue(c.acts.values.all { it.ring == null }, "a still picture has no ring")
        }
        val s = Scene(emptyMap(), emptyMap(), does = mapOf('L' to "kick", 'F' to "touch"))
        assertEquals(listOf(Pair("kick", Colors.LEADER), Pair("touch", Colors.FOLLOWER)), s.doing())
        assertEquals(listOf(Pair("kick", Colors.INK)), Scene(emptyMap(), emptyMap(), does = mapOf('L' to "kick", 'F' to "kick")).doing())
        val jumps = Timeline(Composer.compose(made, listOf(SeqItem("test jumps", null, null, 0, true, "test jumps")), "side", swing), swing)
        assertEquals(listOf("start", "1 jump", "5 kick", "6", "6& jump", "7 touch", "8 jump"), cellsOf(jumps, stopsOf(jumps), Texts.START).map { it.words(small = false) })
        for (c in cellsOf(jumps, stopsOf(jumps), Texts.START).filter { it.what == "jump" }) for (w in c.weights.values)
            assertTrue(abs(w['L']!! - 0.5) < 1e-6 && abs(w['R']!! - 0.5) < 1e-6 && c.acts.isEmpty(), "${c.label}: after a landing on both feet each carries half: ${c.weights}")
    }

    /** a mess around: the foot lands, half of the weight stays on the other one, and either may go next */
    @Test fun aStandOnBothFeet() {
        val made = DanceData.parse(File("../dance/editor/test/acts_ref.json").readText())
        val e = made.elements.first { it.name == "test both feet" }
        assertEquals(Free("L", "R"), e.mayBegin, "it is no jump: the other foot stands meanwhile, so it needs its own free foot"); assertEquals(Free("L", "R"), e.endFree)
        val tl = Timeline(Composer.compose(made, listOf(SeqItem(e.name, null, null, 0, true, e.name)), "side", swing), swing)
        val cells = cellsOf(tl, stopsOf(tl), Texts.START)
        assertEquals(listOf("start", "1 both feet", "4 both feet", "5 touch", "6 both feet", "7", "8 touch"), cells.map { it.words(small = false) })
        for (c in cells.filter { it.what == Texts.BOTH }) for (w in c.weights.values) assertTrue(abs(w['L']!! - 0.5) < 1e-6 && abs(w['R']!! - 0.5) < 1e-6 && c.acts.isEmpty(), "${c.label}: ${c.weights}")
        assertEquals(1.0, cells[3].weights['L']!!['R']!!, 1e-6, "on 5 his left foot touches, so the right one carries him")
        val air = generateSequence(0.0) { if (it < 8) it + 0.02 else null }.maxOf { t -> tl.actsAt(t).values.maxOfOrNull { it.lift } ?: 0.0 }
        assertEquals(0.0, air, 1e-9, "nothing in it is drawn as a kick or a jump")
        val cut = e.copy(steps = e.steps.filter { it.count == "1" }); assertEquals(Free("LR", "LR"), cut.endFree, "after it either foot may go")
    }

    /** the feet that a version begins with: hers is the mirror of his unless the element says otherwise, and a landing on both
     *  feet may follow, or go before, either foot */
    @Test fun whoseFeetAreFree() {
        val made = DanceData.parse(File("../dance/editor/test/acts_ref.json").readText())
        fun e(name: String) = made.elements.first { it.name == name }
        assertEquals("L", e("test kicks").free.key); assertEquals("RR", e("test same foot").free.key)
        assertEquals(Free("LR", "LR"), e("test jumps").mayBegin); assertEquals(Free("LR", "LR"), e("test jumps").endFree)
        assertEquals(Free("L", "R"), e("test touches").endFree, "a touch at the end leaves the same foot free")
        assertEquals("RR", e("test her change").endFree.key, "she takes one step more than he does")
        val taps = e("test only taps"); assertEquals(Free("L", "R"), taps.endFree, "she only taps: the same foot stays free")
        assertEquals(Pair('L', Placement(34.0, 0.0, 0.0)), taps.standsAtEnd('F', made.states["side"]!!.feet), "and she stands where she stood at the start")
        val round = e("test mess around"); assertEquals(Pair('R', Placement(20.0, 0.0, 0.0)), round.standsAtEnd('L', made.states["side"]!!.feet), "the foot he did not move carries him at the end")
        assertEquals(1, made.candidates("test same foot", "side", Free("R", "R")).size)
        assertEquals(0, made.candidates("test same foot", "side", Free("L", "R")).size, "not with his left foot free")
        assertEquals(1, made.candidates("test same foot", "side", Free("LR", "LR")).size, "after a jump either foot may go")
        fun compose(vararg names: String, begin: Free? = null) = Composer.compose(made, names.map { SeqItem(it, null, null, 0, true, it) }, "side", swing, begin)
        val same = compose("test same foot")
        assertTrue(same.errors.isEmpty() && same.closes, "nobody said with which feet it begins: with those that can dance it")
        assertEquals("RR", same.startFree.key)
        val wrong = compose("test kicks", "test same foot")
        assertEquals(listOf("'test same foot' from side begins with his right and her right foot, but his left and her right foot are free here (element 2 of 2)"), wrong.errors)
        assertEquals(listOf("left foot free", "right foot free", "both left feet free", "both right feet free"), listOf(Free('L'), Free('R'), Free('L', 'L'), Free('R', 'R')).map { Texts.free(it) })
    }

    /** an element without a dancer's part, or with a kind of step this app does not know, cannot be danced: it is left out, as
     *  model.element_problem says; one in which a dancer only taps can */
    @Test fun anElementItCannotDanceIsLeftOut() {
        fun count(his: String, hers: String?): Int {
            fun step(d: Char, f: Char, x: Int, kind: String) = """{"count": "1", "dancer": "$d", "foot": "$f", "x": $x, "y": 10, "heading": 0, "kind": $kind}"""
            return DanceData.parse("""{"states": {}, "elements": [{"name": "a", "start_state": "side", "end_state": "side", "beats": 1, "steps": [${step('L', 'L', 0, his)}${if (hers == null) "" else ", " + step('F', 'R', 54, hers)}]}]}""").elements.size
        }
        assertEquals(1, count("null", "null"), "two steps")
        assertEquals(1, count("null", "\"touch\""), "he steps, she only taps")
        assertEquals(0, count("null", null), "she has nothing to do yet")
        assertEquals(0, count("\"hop\"", "null"), "an unknown kind")
    }

    // ------------------------------------------------------------------ against the Python model

    private fun close(a: Double, b: Double, what: String, by: Double = 1e-6) { if (abs(a - b) > by) fail("$what: Kotlin $a, Python $b") }

    private fun compare(what: String, r: Composed, py: JsonObj) {
        assertEquals(py.optArr("errors").strings(), r.errors, "$what: errors")
        close(r.length, py.num("length"), "$what: length")
        assertEquals(py.str("end_state"), r.endState, "$what: end state")
        assertEquals(Free(py.str("start_free"), py.str("start_free_f")), r.startFree, "$what: the free feet at the start")
        assertEquals(Free(py.str("end_free"), py.str("end_free_f")), r.endFree, "$what: the free feet at the end")
        assertEquals(py.optBool("closes", false), r.closes, "$what: closes on itself")
        val pe = py.arr("elements")
        assertEquals(pe.size, r.elements.size, "$what: number of elements")
        for (i in 0 until pe.size) {
            val a = r.elements[i]; val b = pe.obj(i)
            assertEquals(b.str("name"), a.name, "$what: element $i")
            close(a.start, b.num("start"), "$what: element $i start")
            assertEquals(b.str("start_state"), a.startState, "$what: element $i (${a.name}) start state")
            assertEquals(b.str("end_state"), a.endState, "$what: element $i (${a.name}) end state")
        }
        val ps = py.arr("steps")
        assertEquals(ps.size, r.steps.size, "$what: number of steps")
        // the same steps; two that land at the same instant may be listed in either order
        fun key(t: Double, dancer: String, foot: String) = "${(t * 1e6).toLong()} $dancer $foot"
        val mine = r.steps.associateBy { key(it.t, it.dancer.toString(), it.foot.toString()) }
        for (i in 0 until ps.size) {
            val b = ps.obj(i)
            val a = mine[key(b.num("t"), b.str("dancer"), b.str("foot"))] ?: fail("$what: no step at beat ${b.num("t")} for ${b.str("dancer")} ${b.str("foot")}")
            val at = "$what: step at beat ${a.t} ${a.dancer}.${a.foot}"
            close(a.x, b.num("x"), "$at x"); close(a.y, b.num("y"), "$at y"); close(a.heading, b.num("heading"), "$at heading")
            assertEquals(b.int("element"), a.element, "$at element")
            assertEquals(b.optStr("kind", ""), a.kind?.word ?: if (a.both) "both" else "", "$at: a step, a touch, a kick, or onto both feet")
            val via = b.optArr("via")
            assertEquals(via?.size ?: 0, a.via.size, "$at anchors of the path")
            if (via != null) for (q in 0 until via.size) { close(a.via[q].first, via.arr(q).num(0), "$at anchor $q x"); close(a.via[q].second, via.arr(q).num(1), "$at anchor $q y") }
        }
    }

    @Test fun theSameDanceAsThePythonModel() {
        val path = System.getenv("SIXSTEP_FIXTURE")
        if (path.isNullOrEmpty() || !File(path).exists()) { println("no SIXSTEP_FIXTURE: the comparison with the Python model is skipped (run tools/check_engine.py)"); return }
        val fx = Json.obj(File(path).readText())
        val sw = fx.num("swing")
        val cs = fx.arr("courses")
        assertEquals(courses.all.map { it.id }, (0 until cs.size).map { cs.obj(it).str("id") })
        for (k in 0 until cs.size) sameDance(cs.obj(k), sw)
    }

    private fun sameDance(fx: JsonObj, sw: Double) {
        val course = courses.find(fx.str("id")); val data = dataOf(course); val store = storeOf(course)
        val comps = fx.arr("compositions")
        var n = 0
        for (i in 0 until comps.size) {
            val o = comps.obj(i)
            val c = store.find(o.str("name")) ?: fail("no composition ${o.str("name")}")
            compare("composition ${c.name}", Composer.compose(data, store.sequence(c), c.startState, sw), o.obj("composed")); n++
        }
        val blocks = fx.arr("blocks")
        for (i in 0 until blocks.size) {
            val o = blocks.obj(i)
            val p = Piece.find(data, store, Piece.BLOCK, o.str("name")) ?: fail("no block ${o.str("name")}")
            compare("block ${p.name}", p.compose(data, sw), o.obj("composed")); n++
        }
        val els = fx.arr("elements")
        for (i in 0 until els.size) {
            val o = els.obj(i)
            val vs = data.variants(o.str("name"))
            val k = vs.indexOfFirst { it.startState == o.str("start_state") && it.free.key == o.str("free") && it.endState == o.str("end_state") }
            if (k < 0) fail("no element ${o.str("name")} from ${o.str("start_state")} (${o.str("free")}) to ${o.str("end_state")}")
            val p = Piece.find(data, store, Piece.ELEMENT, o.str("name"), k)!!
            compare("element ${p.name} from ${o.str("start_state")} ${o.str("free")} to ${o.str("end_state")}", p.compose(data, sw), o.obj("composed")); n++
        }
        println("${course.name}: the same dance as the Python model, $n pieces compared")
    }
}
