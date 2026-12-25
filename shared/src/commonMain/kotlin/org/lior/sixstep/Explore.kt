package org.lior.sixstep

/** What the explore page lists of a course (the user's layout draft, 2026-10-28; of one course since 2026-12-25): three
 *  groups. Elements: the user's own list, in their order, whether each is an element or a building block underneath
 *  (2026-10-29; Course.picks), or, for a course without such a list, every element of its own that is more than a single
 *  step (the Charleston's "touch back", one beat, is a building block: the user, 2026-12-25); Compositions, with the
 *  quick recap; Building Blocks: everything else. Each row has its versions (the starting conditions of an element; a
 *  building block or a composition has one). */
class ExploreModel(data: DanceData, store: CompositionStore, course: Course) {
    /** a row of the Elements group: a name, and when only some of its versions are elements, their start and end states
     *  (its other versions are building blocks) */
    class Pick(val name: String, val only: Set<Pair<String, String>>? = null)

    /** one way to dance a row's piece: an element from one starting condition, or the one way of a block or composition.
     *  `facing`: where it starts and ends; `foot`, `footShort`: which feet begin it; a draft (read from a class video, and not
     *  taken over by the user yet) says so at the start of its line, where it is never cut away. */
    class Version(val piece: Piece, val facing: String, foot: String, footShort: String, val cells: List<StepCell>,
                  val startState: String, val endState: String, val draft: Boolean, val beats: Double) {
        private val mark = if (draft) Texts.DRAFT + " · " else ""
        /** all of it in one line: under a name, and in the list of the versions */
        val line = "$mark$facing · $foot"
        /** the second line of the version button and, short, of a pill; the first is `facing` */
        val foot = mark + foot
        val footShort = mark + footShort
    }

    /** `key`: the name under which the version chosen is remembered */
    class Row(val name: String, val versions: List<Version>, val key: String) {
        val title: String get() = name.split(' ').joinToString(" ") { w -> w.replaceFirstChar { it.uppercaseChar() } }
    }

    val elements: List<Row>
    val compositions: List<Row>
    val blocks: List<Row>
    /** the poses of every version of every element: what usual looks like (the start positions aside) */
    val corpus: List<DoubleArray>

    init {
        fun version(p: Piece, draft: Boolean = false): Version? {
            val c = p.compose(data, Piece.SWING)
            if (c.errors.isNotEmpty()) return null
            val t = Timeline(c, Piece.SWING)
            return Version(p, c.startState.replace('_', ' ') + " → " + c.endState.replace('_', ' '),
                Texts.free(c.startFree), Texts.free(c.startFree, short = true),
                cellsOf(t, stopsOf(t), Texts.START), c.startState, c.endState, draft, c.length)
        }
        val elementRows = LinkedHashMap<String, List<Version>>()
        val lent = HashSet<Version>()      // another course's elements, which this course's dances need
        for (name in data.names) {
            val vs = data.variants(name).mapIndexedNotNull { i, e -> Piece.find(data, store, Piece.ELEMENT, name, i)?.let { version(it, e.draft) }?.also { if (e.borrowed) lent.add(it) } }
            if (vs.isNotEmpty()) elementRows[name] = vs
        }
        val blockRows = LinkedHashMap<String, List<Version>>()
        for (c in store.subs) {
            val vs = listOfNotNull(Piece.find(data, store, Piece.BLOCK, c.name)?.let { version(it) })
            if (vs.isNotEmpty()) blockRows[c.name] = vs
        }
        corpus = elementRows.values.flatMap { vs -> vs.flatMap { v -> v.cells.drop(1).mapNotNull { Rarity.descriptor(it.feet) } } }
        fun rowFor(name: String): Pair<String, List<Version>>? =
            (elementRows.entries.firstOrNull { it.key.equals(name, true) } ?: blockRows.entries.firstOrNull { it.key.equals(name, true) })?.toPair()
        // a name can have rows in two groups (some versions elements, the others building blocks): each remembers its own
        fun key(vs: List<Version>, name: String, group: String) =
            "explore_version_" + (if (course.main) "" else course.id + "_") + vs[0].piece.kind + "_" + name + (if (group == "blocks" && vs[0].piece.kind == Piece.ELEMENT) "_block" else "")
        val picked = course.picks?.mapNotNull { pick ->
            rowFor(pick.name)?.let { (name, vs) ->
                val only = pick.only
                val keep = if (only == null) vs else vs.filter { (it.startState to it.endState) in only }
                if (keep.isEmpty()) null else Pair(name, keep)
            }
        } ?: elementRows.mapNotNull { (name, vs) -> vs.filter { it !in lent && it.beats > 1 }.takeIf { it.isNotEmpty() }?.let { Pair(name, it) } }
        elements = picked.map { (name, vs) -> Row(name, vs, key(vs, name, "elements")) }
        // every version not in the Elements group is a building block, under the same name
        val shown = picked.flatMap { it.second }.toSet()
        blocks = (elementRows + blockRows).mapNotNull { (name, vs) -> vs.filter { it !in shown }.takeIf { it.isNotEmpty() }?.let { Row(name, it, key(it, name, "blocks")) } }
        compositions = store.compositions.mapNotNull { c ->
            Piece.find(data, store, Piece.COMPOSITION, c.name)?.let { version(it, c.draft) }?.let { Row(c.name, listOf(it), key(listOf(it), c.name, "compositions")) }
        }
    }

    /** the picture a row opens on: the step of this version that stands out most */
    fun centre(v: Version): Int = Rarity.centre(v.cells, corpus)
}
