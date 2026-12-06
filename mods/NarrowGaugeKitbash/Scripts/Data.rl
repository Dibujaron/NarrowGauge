// Data.rl - defines the kitbash locos and their tenders as variants of the stock ones.
//
// modifyAs deep-copies a stock definition under a new identifier. The copy stays attached to the stock
// pack, so its "./" asset references (model, options, builder photos) still resolve there: we ship no
// game assets, and the stock locos are untouched. The narrowing itself happens in NarrowGaugeKitbash.dll
// when a kitbash loco's model loads.

func named(item, name, description) {
    item["metadata"]["name"] = name
    item["metadata"]["description"] = description
}

// Point a loco at kitbash tenders, keeping each pairing's settings (priority, drawbar, builder photo).
// pairs: [[stock tender, kitbash tender], ...]
func retender(item, pairs) {
    let old = item["definition"]["tenders"]
    let fresh = {}
    for pair in pairs {
        let pairing = old == null ? null : old[pair[0]]
        fresh[pair[1]] = pairing == null ? {} : pairing
    }
    item["definition"]["tenders"] = fresh
}

func tender(definitions, stockId, newId, name, description) {
    definitions.modifyAs(stockId, newId, (item) => { named(item, name, description) })
}

func modifyDefinitions(definitions) {
    tender(definitions, "rr/lt-262-g16", "dibujaron/lt-262-gn16", "Gn-16 Tender", "Tender for the Gn-16, 3 ft gauge")
    tender(definitions, "rr/lt-260-g24", "dibujaron/lt-260-gn24", "Gn-24 Tender", "Tender for the Gn-24, 3 ft gauge")
    tender(definitions, "rr/lt-460-t17", "dibujaron/lt-460-an17", "An-17 Tender", "Tender for the An-17, 3 ft gauge")
    tender(definitions, "rr/lt-280-c25", "dibujaron/lt-280-cn25", "Cn-25 Tender", "Tender for the Cn-25, 3 ft gauge")
    tender(definitions, "rr/lt-282-k35", "dibujaron/lt-282-kn35", "Kn-35 Tender", "Tender for the Kn-35, 3 ft gauge")

    definitions.modifyAs("rr/ls-262-g16", "dibujaron/ls-262-gn16", (item) => {
        named(item, "Gn-16 Prairie", "2-6-2 Steam Locomotive, 3 ft gauge (kitbashed G-16)")
        retender(item, [["rr/lt-262-g16", "dibujaron/lt-262-gn16"], ["rr/lt-460-t17", "dibujaron/lt-460-an17"]])
    })
    definitions.modifyAs("rr/ls-260-g24", "dibujaron/ls-260-gn24", (item) => {
        named(item, "Gn-24 Mogul", "2-6-0 Steam Locomotive, 3 ft gauge (kitbashed G-24)")
        retender(item, [["rr/lt-260-g24", "dibujaron/lt-260-gn24"]])
    })
    definitions.modifyAs("rr/ls-460-t17", "dibujaron/ls-440-an17", (item) => {
        named(item, "An-17 American", "4-4-0 Steam Locomotive, 3 ft gauge (kitbashed T-17, front driver removed)")
        retender(item, [["rr/lt-460-t17", "dibujaron/lt-460-an17"]])
        // Drivers: the T-17's three axles, 2.181 m apart, become the rear two. The group's centre moves back
        // by half a spacing, and adhesion drops with the axle.
        let d = item["definition"]
        let drivers = d["wheelsets"][d["mainDriverIndex"]]
        let spacing = drivers["length"] / (drivers["numberOfAxles"] - 1)
        drivers["offset"] = drivers["offset"] - spacing / 2
        drivers["length"] = spacing
        drivers["numberOfAxles"] = 2
        d["weightOnDrivers"] = d["weightOnDrivers"] * 2 / 3
    })
    definitions.modifyAs("rr/ls-280-c25", "dibujaron/ls-280-cn25", (item) => {
        named(item, "Cn-25 Consolidation", "2-8-0 Steam Locomotive, 3 ft gauge (kitbashed C-25)")
        retender(item, [["rr/lt-280-c25", "dibujaron/lt-280-cn25"]])
    })
    definitions.modifyAs("rr/ls-282-k35", "dibujaron/ls-282-kn35", (item) => {
        named(item, "Kn-35 Logging Mikado", "2-8-2 Steam Locomotive, 3 ft gauge (kitbashed K-35)")
        retender(item, [["rr/lt-282-k35", "dibujaron/lt-282-kn35"]])
    })
}
