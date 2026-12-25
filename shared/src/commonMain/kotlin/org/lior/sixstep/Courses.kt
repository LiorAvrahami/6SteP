package org.lior.sixstep

/** A course (dance/courses.json): everything the app shows belongs to one, and each has its own files, so that nothing
 *  that is added to one can change another. `color` is that of the course button and the title ("#RRGGBB"). `picks`: the
 *  rows of its Elements list in their order, or null: every element of the course, in the order of its classes. `main`: the
 *  user's first course, whose files and remembered choices keep the names they had before there were others. */
class Course(val id: String, val name: String, val color: String, val skeletons: String, val compositions: String, val picks: List<ExploreModel.Pick>?, val main: Boolean)

/** The courses the user keeps apart (2026-12-25: "it's best to have separation between the courses"), in the order of the
 *  menu behind the button in the launcher's top left corner. `main` is the one the app starts with before anybody has
 *  chosen; a front remembers the choice under PREF. */
class Courses(val all: List<Course>, val main: Course) {
    /** the course with this id; the main one when there is none (a course that was taken out, or nothing chosen yet) */
    fun find(id: String?): Course = all.firstOrNull { it.id == id } ?: main

    companion object {
        const val PREF = "course"
        const val FILE = "dance/courses.json"

        fun parse(text: String): Courses {
            val root = Json.obj(text); val list = root.arr("courses")
            val main = root.str("default")
            val all = (0 until list.size).map { i ->
                val o = list.obj(i); val rows = o.optArr("elements")
                Course(o.str("id"), o.str("name"), o.str("color"), o.str("skeletons"), o.str("compositions"), rows?.let { a -> (0 until a.size).map { k -> pick(a, k) } }, o.str("id") == main)
            }
            return Courses(all, all.firstOrNull { it.main } ?: throw IllegalArgumentException("courses.json: no course $main"))
        }

        /** a row of an Elements list: a name, or {"name", "only": [[start, end], …]} */
        private fun pick(a: JsonArr, k: Int): ExploreModel.Pick {
            val o = try { a.obj(k) } catch (e: IllegalArgumentException) { return ExploreModel.Pick(a.str(k)) }
            val only = o.optArr("only") ?: return ExploreModel.Pick(o.str("name"))
            return ExploreModel.Pick(o.str("name"), (0 until only.size).map { i -> only.arr(i).let { it.str(0) to it.str(1) } }.toSet())
        }
    }
}
