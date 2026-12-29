// The Uintah & Western's tour, in the game's tutorial window. Opened by src/Tutorial.cs.
// book, bookbuilder, bookrunner and pagecontext are the game's own (StreamingAssets/Tutorial).

from bookbuilder import BookBuilder
from book import Book
from bookrunner import BookRunner

import uw_tour_pages

// One chapter, so there is no table of contents: straight into the tour, and Finish closes the window.
class TourRunner is BookRunner {
    init(book) {
        super.init(book)
    }

    func tableOfContents() {
        self.ctx.properties["chapter_id"] = "tour"
        self._run()
    }

    func endChapter(chapter) {
        uw_tour_pages.clearArrow(self.ctx.ui)
        self.ctx.properties["page_id"] = null
        self.ctx.markComplete()
    }
}

var tutorial = {
    "title": "Welcome to the Uintah & Western",
    "closeMessage": "You can pick the tour up again from this page with the Tutorial button in the upper right corner.",

    "run": (ctx) => {
        var book = Book()
        BookBuilder(book).chapter(uw_tour_pages.chapter)
        TourRunner(book).run(ctx)
    }
}
