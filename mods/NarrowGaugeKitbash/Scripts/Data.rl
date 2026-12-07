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

// A stock car on narrowed trucks; the body keeps its stock width. IDs end in "-n3": NarrowGaugeKitbash.dll
// narrows the trucks of any dibujaron/*-n3 car.
func narrowCar(definitions, stockId, newId) {
    definitions.modifyAs(stockId, newId, (item) => {
        item["metadata"]["name"] = item["metadata"]["name"] + " (3 ft)"
    })
}

// Shortened cars: NarrowGaugeKitbash.dll cuts the band (-halfCut, +halfCut) out of the body mesh (CarShortener.cs,
// same halfCut). Here the definition follows: everything outboard of the band moves in by halfCut.
func cutZ(z, halfCut) {
    if z >= halfCut { return z - halfCut }
    if z <= -halfCut { return z + halfCut }
    // Inside the removed band: park beside the centre, keeping the side.
    return z >= 0 ? 0.5 : -0.5
}

func cutPosition(component, halfCut) {
    let p = component["transform"]["position"]
    component["transform"]["position"] = [p[0], p[1], cutZ(p[2], halfCut)]
}

// keptFraction: share of the body length (and so of seats, weight, price) that remains.
func shortenCar(item, halfCut, keptFraction) {
    let d = item["definition"]
    d["length"] = d["length"] - 2 * halfCut
    d["truckSeparation"] = d["truckSeparation"] - 2 * halfCut
    d["weightEmpty"] = d["weightEmpty"] * keptFraction
    d["basePrice"] = d["basePrice"] * keptFraction
    for slot in d["loadSlots"] ?? [] {
        slot["maximumCapacity"] = slot["maximumCapacity"] * keptFraction
    }
    let components = d["components"]
    for key in components {
        let c = components[key]
        if c["kind"] == "Seat" || c["kind"] == "Ladder" { cutPosition(c, halfCut) }
        if c["kind"] == "DetailModel" && c["count"] != null && c["offset"] != null {
            // A row of detail models (seat rows): keep the rows outside the band, closed up.
            let p = c["transform"]["position"]
            let step = c["offset"][2]
            var kept = 0
            var first = null
            for i in 0..<c["count"] {
                let z = p[2] + i * step
                if z >= halfCut || z <= -halfCut {
                    kept = kept + 1
                    if first == null { first = cutZ(z, halfCut) }
                }
            }
            c["count"] = kept
            if first != null { c["transform"]["position"] = [p[0], p[1], first] }
        }
    }
}

// stockId: the coach (rr/pb-…) or its stock MoW conversion (rr/mwx-…, own model, same body and length).
func shortPullman(definitions, stockId, newId, halfCut, kind, label) {
    definitions.modifyAs(stockId, newId, (item) => {
        item["metadata"]["name"] = "Pullman 1900 Open Platform " + kind + ", " + label + " (3 ft)"
        shortenCar(item, halfCut, (19.85 - 2 * halfCut) / 19.85)
    })
}

func modifyDefinitions(definitions) {
    // Pullman 1900 coach (stock 20 windows, 19.85 m), shortened. halfCut must be a window-post centre and match
    // CarShortener.cs: 16 windows 1.769, 14 windows 2.632, 12 windows 3.4945, 10 windows 4.357.
    shortPullman(definitions, "rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-16w-n3", 1.769, "Coach", "53 ft")
    shortPullman(definitions, "rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-n3", 3.4945, "Coach", "42 ft")
    // The stock work-car conversion of the coach, cut the same way as the coaches.
    shortPullman(definitions, "rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-16w-n3", 1.769, "Work Car", "53 ft")
    shortPullman(definitions, "rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-n3", 3.4945, "Work Car", "42 ft")

    // Freight cars and cabooses under 40 ft (trimmed: no Single Dome tank car, steel or USRA cabooses).
    narrowCar(definitions, "rr/hma-hopper-u18", "dibujaron/hma-hopper-u18-n3")
    narrowCar(definitions, "rr/hm-hopper02", "dibujaron/hm-hopper02-n3")
    narrowCar(definitions, "rr/hmr-hopper03", "dibujaron/hmr-hopper03-n3")
    narrowCar(definitions, "rr/tm-tankcar02", "dibujaron/tm-tankcar02-n3")
    narrowCar(definitions, "rr/tm-utccicc104", "dibujaron/tm-utccicc104-n3")
    narrowCar(definitions, "rr/fm-flatcar03", "dibujaron/fm-flatcar03-n3")
    narrowCar(definitions, "rr/gb-gondola3", "dibujaron/gb-gondola3-n3")
    narrowCar(definitions, "rr/gs-gondola06", "dibujaron/gs-gondola06-n3")
    narrowCar(definitions, "rr/xm-boxcar05", "dibujaron/xm-boxcar05-n3")
    narrowCar(definitions, "rr/xm-sou-class-su-36ft", "dibujaron/xm-sou-class-su-36ft-n3")
    // Skeleton log car (40 ft, just over the cutoff): log industries on a 3 ft map need one to order.
    narrowCar(definitions, "rr/fl-skeleton01", "dibujaron/fl-skeleton01-n3")
    narrowCar(definitions, "rr/ne-caboose01", "dibujaron/ne-caboose01-n3")
    narrowCar(definitions, "rr/ne-caboose03", "dibujaron/ne-caboose03-n3")

    tender(definitions, "rr/lt-262-g16", "dibujaron/lt-262-gn16", "Gn-16 Tender", "Tender for the Gn-16, 3 ft gauge")
    tender(definitions, "rr/lt-260-g24", "dibujaron/lt-260-gn24", "Gn-24 Tender", "Tender for the Gn-24, 3 ft gauge")
    tender(definitions, "rr/lt-460-t17", "dibujaron/lt-460-an17", "An-17 Tender", "Tender for the An-17, 3 ft gauge")
    tender(definitions, "rr/lt-280-c25", "dibujaron/lt-280-cn25", "Cn-25 Tender", "Tender for the Cn-25, 3 ft gauge")
    tender(definitions, "rr/lt-282-k35", "dibujaron/lt-282-kn35", "Kn-35 Tender", "Tender for the Kn-35, 3 ft gauge")
    tender(definitions, "rr/lt-462-p18", "dibujaron/lt-462-pn18", "Pn-18 Tender", "Tender for the Pn-18, 3 ft gauge")
    tender(definitions, "rr/lt-2442-l27", "dibujaron/lt-2442-ln27", "Ln-27 Tender", "Tender for the Ln-27, 3 ft gauge")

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
        // by half a spacing.
        let d = item["definition"]
        let drivers = d["wheelsets"][d["mainDriverIndex"]]
        let spacing = drivers["length"] / (drivers["numberOfAxles"] - 1)
        drivers["offset"] = drivers["offset"] - spacing / 2
        drivers["length"] = spacing
        drivers["numberOfAxles"] = 2
        // Adhesion: the game slips when tractive effort > weightOnDrivers * friction (0.33 dry at a standstill,
        // ~0.28 at speed), and once slipping the grip falls to 10% of that weight. With the cylinders unchanged
        // (~16,900 lbf), cutting the T-17's 66,000 lb to 2/3 (44,000 lb) slipped at any heavy throttle. The
        // weight goes to the bogie and the remaining drivers instead: 60,000 lb (69% of the engine, normal for
        // a 4-4-0), factor of adhesion ~3.6.
        d["weightOnDrivers"] = 60000
    })
    definitions.modifyAs("rr/ls-280-c25", "dibujaron/ls-280-cn25", (item) => {
        named(item, "Cn-25 Consolidation", "2-8-0 Steam Locomotive, 3 ft gauge (kitbashed C-25)")
        retender(item, [["rr/lt-280-c25", "dibujaron/lt-280-cn25"]])
    })
    definitions.modifyAs("rr/ls-282-k35", "dibujaron/ls-282-kn35", (item) => {
        named(item, "Kn-35 Logging Mikado", "2-8-2 Steam Locomotive, 3 ft gauge (kitbashed K-35)")
        retender(item, [["rr/lt-282-k35", "dibujaron/lt-282-kn35"]])
    })
    definitions.modifyAs("rr/ls-462-p18", "dibujaron/ls-462-pn18", (item) => {
        named(item, "Pn-18 Pacific", "4-6-2 Steam Locomotive, 3 ft gauge (kitbashed P-18)")
        // The P-18's JSON uses the legacy tenderIdentifier field, but the game migrates it into the tenders
        // map on load, before this script runs, so retender works as for the others.
        retender(item, [["rr/lt-462-p18", "dibujaron/lt-462-pn18"]])
    })
    // Articulated (2-4-4-2 Mallet): NarrowGaugeKitbash.dll narrows the rear engine (main body) and the front
    // engine set ("front") separately. The stock L-27 takes most stock tenders; keep the ones we have 3 ft versions of.
    definitions.modifyAs("rr/ls-2442-l27", "dibujaron/ls-2442-ln27", (item) => {
        named(item, "Ln-27 Mallet", "2-4-4-2 Articulated Steam Locomotive, 3 ft gauge (kitbashed L-27)")
        retender(item, [["rr/lt-2442-l27", "dibujaron/lt-2442-ln27"], ["rr/lt-280-c25", "dibujaron/lt-280-cn25"], ["rr/lt-282-k35", "dibujaron/lt-282-kn35"], ["rr/lt-462-p18", "dibujaron/lt-462-pn18"], ["rr/lt-460-t17", "dibujaron/lt-460-an17"]])
    })
}
