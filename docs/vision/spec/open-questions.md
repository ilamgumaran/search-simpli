# What this draft does not know

**Status: Proposed.** They continue the vision's [register](../open-questions.md); a later task joins the two. T: a test can settle it. M: the maintainer. R: reading.

| Id | Question | By | How it could be known | Waits for it |
| --- | --- | --- | --- | --- |
| **VQ-101** | Does a plan need "must not hold this word", "or" between filters, choices within one facet? | T, M | Real questions of a shop and of a person | The first shop |
| **VQ-102** | Could nested caps (at most 5 per shop, and 1 per variant inside a shop) be allowed? By reasoning they stay exact, since each variant lies in one shop | T | The random trees of this suite with two nested caps | Only if someone asks |
| **VQ-103** | How often does the bound from the plan alone say `yes` where nothing would have changed? If nearly always, the flag is noise | T | Judged sets cut in parts, with parts left out | SPEC-ANSWER-15 |
| **VQ-104** | May a required word be met by the title alone, as here? | T | The J2 questions and a shop's | SPEC-PLAN-08 |
| **VQ-105** | How does a document larger than one message travel to a copy? | T | Pieces with a hash each; design with the copies | Option `copies` |
| **VQ-106** | Should the cutters (`md-section-v1`, plain text) be written out as rules with vectors? Without them two implementations cannot share a collection of files | M, T | The chunking goldens exist; the text does not | A second implementation that indexes files |
| **VQ-107** | How is a place given in things without lines: a page, a second in a recording, a cell? | M | Look at what hosts can say | PDF and other formats |
| **VQ-108** | `sequence` and `data_digest` tell that *something* changed, also when only hidden documents did. Is that acceptable? A sequence per set of labels would close it and cost much | M, T | Work out the cost | Shared collections |
| **VQ-109** | Which signature and which form of key? | R, M | A reader who knows the field. Not chosen here on purpose | Option `signed`, every realm |
| **VQ-110** | `keep_until` serves two opposite wishes: gone by that day, and not gone before it. Two fields? | M | Decide with the first case of law | Option `copies` |
| **VQ-111** | Does every usual language write a binary32 number as SPEC-MSG-06 asks, without special care? | T | JavaScript does: 20,028 numbers came back unchanged. A few lines each in Swift, Kotlin, Go, Rust | The second implementation |
| **VQ-112** | Does the Zig engine give the bits of the scoring vectors? For one contribution a copy of its expression does. For the title, by reading, not always: it adds in another order | T | Feed the vectors to `scoring.zig` and `title_field.zig` in a test | Phase 3 |
