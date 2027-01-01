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

// Curve limit (degrees of curve, 100 ft chord). Without maximumCurveDegrees a car gets 23° and a steam loco a value
// derived from its wheelbase that counts the pony and trailing trucks as rigid with the drivers
// (SteamLocomotiveDefinition.EffectiveMaximumCurvatureDegrees): the stock K-35 comes out at 21°, the C-25 at 19°.
// A train takes the lowest limit of its cars, and past it the curve speed falls linearly to 5 mph at limit + 15°
// (TrainMath.MaximumSpeedMphForCurve). Narrow gauge equipment was built for sharp curves (lateral-motion and blind
// drivers, radial trailing trucks): 40°, the game's own "permissive" value (diesels, Pullmans), about a 44 m radius,
// for cars, tenders and the short engines. The big engines keep the stock wheelbase, longer than a real 3 ft engine's,
// so they get 30° (about 58 m), about what real 3 ft Consolidations and Mikados were run on (0.4.1). Below the
// limit the speed is the track's own (143 * deg^-0.57 mph, less 3 mph or 20%), the same for every engine.
var NarrowCurveDegrees = 40
var BigLocoCurveDegrees = 30
func curveLimit(item, degrees) {
    item["definition"]["maximumCurveDegrees"] = degrees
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

// Gauges: everything comes in 3 ft, metre and 3 ft 6 in. The 3 ft versions keep the ids 0.1.x shipped
// with; the others add a suffix. Their names add the gauge,
// as only the family's main shows in the placer and equipment window (GaugeRegistration.cs, which must list every
// definition made here). gauge: [id suffix, name suffix, label for descriptions].
var ThreeFoot = ["", "", "3 ft"]
var Cape = ["-3ft6in", " (3 ft 6 in)", "3 ft 6 in"]
var Metre = ["-metre", " (metre)", "metre"]

func tender(definitions, stockId, newId, name, gauge) {
    definitions.modifyAs(stockId, newId + gauge[0], (item) => {
        named(item, name + " Tender" + gauge[1], "Tender for the " + name + ", " + gauge[2] + " gauge")
        curveLimit(item, NarrowCurveDegrees)
    })
}

// The load space (LoadModelVolume) of a car, raised to height metres. The game picks a load's model by whether
// the model's minimum size fits that space, and otherwise shows the generic crates. null leaves it as stock.
func loadSpaceHeight(item, height) {
    if height != null {
        // Components reach the script as a dictionary keyed by name, as in shortenCar.
        let components = item["definition"]["components"]
        for key in components {
            let c = components[key]
            if c["kind"] == "LoadModelVolume" {
                let s = c["size"]
                c["size"] = [s[0], height, s[2]]
            }
        }
    }
}

// A stock car on narrowed trucks, at 3 ft, metre and 3 ft 6 in; the body keeps its stock width. NarrowGaugeKitbash.dll narrows the trucks of the
// cars GaugeRegistration lists. The 3 ft id ends in "-n3", the others in their gauge suffix.
// loadHeight: see loadSpaceHeight (null for most cars).
func narrowCarLoad(definitions, name, loadHeight) {
    definitions.modifyAs("rr/" + name, "dibujaron/" + name + "-n3", (item) => {
        item["metadata"]["name"] = item["metadata"]["name"] + " (3 ft)"
        loadSpaceHeight(item, loadHeight)
        curveLimit(item, NarrowCurveDegrees)
    })
    definitions.modifyAs("rr/" + name, "dibujaron/" + name + Cape[0], (item) => {
        item["metadata"]["name"] = item["metadata"]["name"] + Cape[1]
        loadSpaceHeight(item, loadHeight)
        curveLimit(item, NarrowCurveDegrees)
    })
    definitions.modifyAs("rr/" + name, "dibujaron/" + name + Metre[0], (item) => {
        item["metadata"]["name"] = item["metadata"]["name"] + Metre[1]
        loadSpaceHeight(item, loadHeight)
        curveLimit(item, NarrowCurveDegrees)
    })
}

func narrowCar(definitions, name) {
    narrowCarLoad(definitions, name, null)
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

// keptFraction: share of the body length (and so of weight and price) that remains. Passenger capacity is the seats
// left in the shortened interior instead: two per bench (rr/passenger-seat01 is a walkover seat for two), so the
// 53 ft coach seats 52 and the 42 ft 36 (author, 2026-12-20, playthrough 1: capacities were fractions, 49.3 and 38.9,
// scaled from the stock 60). Other load slots scale with the length.
func shortenCar(item, halfCut, keptFraction) {
    let d = item["definition"]
    d["length"] = d["length"] - 2 * halfCut
    d["truckSeparation"] = d["truckSeparation"] - 2 * halfCut
    d["weightEmpty"] = d["weightEmpty"] * keptFraction
    d["basePrice"] = d["basePrice"] * keptFraction
    var benches = 0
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
            benches = benches + kept
            if first != null { c["transform"]["position"] = [p[0], p[1], first] }
        }
    }
    for slot in d["loadSlots"] ?? [] {
        if slot["requiredLoadIdentifier"] == "rr/passengers" && benches > 0 {
            slot["maximumCapacity"] = 2 * benches
        } else {
            slot["maximumCapacity"] = slot["maximumCapacity"] * keptFraction
        }
    }
}

// The late wooden caboose (rr/ne-caboose03), shortened for 3 ft proportions: 34 ft -> 31 ft over the platforms, body
// 27 ft -> 24 ft, about a D&RGW 3 ft caboose (author, 2026-12-20, playthrough 1: "late wooden is better, but it's
// long"). CarShortener.cs cuts the band -0.95..-0.05 m (centre -0.5, half 0.45) out of the body, in the plain wall
// between the stovepipe and the off-centre cupola, and keeps the car centred: everything beyond the band moves in by
// 0.45 m. Here the definition follows. The side lettering stays centred (z 0 is now the middle of the pier under the
// cupola, 1.6 m between the windows), at most 1.5 m wide so it doesn't run onto the window frames.
var CabooseCut = [-0.5, 0.45]
func cabooseZ(z) {
    if z == 0 { return 0 }
    if z >= CabooseCut[0] + CabooseCut[1] { return z - CabooseCut[1] }
    if z <= CabooseCut[0] - CabooseCut[1] { return z + CabooseCut[1] }
    return CabooseCut[0]
}
func shortCaboose(item) {
    let d = item["definition"]
    let h = CabooseCut[1]
    let kept = (d["length"] - 2 * h) / d["length"]
    d["length"] = d["length"] - 2 * h
    d["truckSeparation"] = d["truckSeparation"] - 2 * h
    d["weightEmpty"] = d["weightEmpty"] * kept
    let components = d["components"]
    for key in components {
        let c = components[key]
        let k = c["kind"]
        if k == "Seat" || k == "Ladder" || k == "Decal" || k == "MarkerLight" || k == "LightFixture" {
            let p = c["transform"]["position"]
            c["transform"]["position"] = [p[0], p[1], cabooseZ(p[2])]
        }
        if k == "Decal" {
            let s = c["size"]
            if s != null {
                if s[0] > 1.5 { c["size"] = [1.5, s[1] * 1.5 / s[0], s[2]] }
            }
        }
    }
}

// The late wooden caboose on narrowed trucks at the three gauges, shortened (shortCaboose above; CarShortener.cs
// does the model for all three ids).
// The 31 ft caboose has its own ids (author, 2026-12-21). It first shipped (0.7.0, internal) as a shortened
// ne-caboose03-n3, but a save checks every coupled cut on load and sends a cut whose car lengths changed to Lost &
// Found: anyone with the 34 ft 3 ft caboose in a train would have lost the whole train. So ne-caboose03-n3, -3ft6in
// and -metre stay the stock 34 ft car on narrow trucks (narrowCar's numbers), and the 31 ft one is
// dibujaron/ne-caboose03-31ft-n3 (family main), -31ft-3ft6in, -31ft-metre.
func lateCabooseAt(definitions, gauge) {
    let oldId = gauge[0] == "" ? "dibujaron/ne-caboose03-n3" : "dibujaron/ne-caboose03" + gauge[0]
    definitions.modifyAs("rr/ne-caboose03", oldId, (item) => {
        item["metadata"]["name"] = item["metadata"]["name"] + (gauge[0] == "" ? " (3 ft)" : gauge[1])
        curveLimit(item, NarrowCurveDegrees)
    })
    let shortId = "dibujaron/ne-caboose03-31ft" + (gauge[0] == "" ? "-n3" : gauge[0])
    definitions.modifyAs("rr/ne-caboose03", shortId, (item) => {
        item["metadata"]["name"] = item["metadata"]["name"] + ", 31 ft" + gauge[1]
        shortCaboose(item)
        curveLimit(item, NarrowCurveDegrees)
    })
}
func lateCaboose(definitions) {
    lateCabooseAt(definitions, ThreeFoot)
    lateCabooseAt(definitions, Cape)
    lateCabooseAt(definitions, Metre)
}

// The drop-bottom gondola (below) stands 0.42 m taller than the plain gondola: two more planks a side and end bulkheads (OreGondolaShape.cs), so
// the two can be told apart. A full load rides 0.25 m higher, so its top still shows over the sides, and stops at the bulkheads (z 4.88).
func raisedLoad(item) {
    let components = item["definition"]["components"]
    for key in components {
        let c = components[key]
        if c["kind"] == "AggregateLoadModel" {
            c["keyframes"] = [
                {"percentFull": 0.0, "size": [2.5, 0.0, 9.74], "position": [0.0, 1.2, 0.0]},
                {"percentFull": 1.0, "size": [2.5, 0.4, 9.74], "position": [0.0, 2.2, 0.0]}
            ]
        }
    }
}

// Drop-bottom gondola (U&W playthrough 1, 2026-12-20; renamed and reweighted 2026-12-21, author): the 35 ft wooden
// gondola with drop doors for ore. Same trucks, so the same gross weight on the rail as the stock car (118,500 lb); the
// door gear (~1,500 lb) comes out of the load: 40,000 lb empty (stock 38,500), 78,500 lb of load (stock 80,000). It
// was 15,000 + 40,000 lb before release, which made it a different class of car from the plain gondola for no reason.
// Its own car type, GBO, so industries can ask for ore gondolas without the work-train and pulpwood gondolas (GB);
// the gondola paint and lettering still apply (the stock styles match G*). Base-game industries that ask for "GB"
// exactly won't take it; "G*" ones will. Name it in an industry's carTypeFilter: copper ore's own filter is "HM*".
// gauge: as for the locos; the 3 ft one is the family main, as for the shortened Pullmans.
func oreGondola(definitions, gauge) {
    let id = gauge[0] == "" ? "dibujaron/gb-gondola3-ore-n3" : "dibujaron/gb-gondola3-ore" + gauge[0]
    definitions.modifyAs("rr/gb-gondola3", id, (item) => {
        named(item, "Drop-bottom Gondola, 35 ft" + gauge[1], "35 ft wooden drop-bottom gondola for ore, 39 tons, " + gauge[2] + " gauge")
        let d = item["definition"]
        d["carType"] = "GBO"
        d["weightEmpty"] = 40000
        for slot in d["loadSlots"] ?? [] {
            slot["maximumCapacity"] = 78500
        }
        raisedLoad(item)
        curveLimit(item, NarrowCurveDegrees)
    })
}

// Stock car (author, 2026-12-30: "boxcars are boring"): the 36 ft boxcar with slatted sides (StockCarShape.cs). Same trucks, weight
// and capacity. Its car type is SM, the AAR's stock car, which the base game doesn't have (StockCarParts.cs registers "S"),
// so no base-game industry orders it: a map names it in an industry's carTypeFilter. The lettering is one line on the letter
// board, with the data on the bottom boards; the boxcar's is spread over siding that isn't there.
func stockCar(definitions, gauge) {
    let id = gauge[0] == "" ? "dibujaron/sm-stockcar-36ft-n3" : "dibujaron/sm-stockcar-36ft" + gauge[0]
    definitions.modifyAs("rr/xm-sou-class-su-36ft", id, (item) => {
        named(item, "Stock Car, 36 ft" + gauge[1], "36 ft stock car with slatted sides, 40 tons, " + gauge[2] + " gauge")
        item["definition"]["carType"] = "SM"
        // The dimensions would be too small to read on the bottom boards, so they are left off.
        let stock = item["definition"]["components"]
        let c = {}
        for key in stock {
            if key != "side-data-5" && key != "side-data-6" { c[key] = stock[key] }
        }
        item["definition"]["components"] = c
        for side in [["1", 1], ["2", -1]] {
            let marks = c["side-reporting-marks-" + side[0]]
            marks["contentFlags"] = 8
            marks["size"] = [1.7, 0.34, 0.05]
            marks["transform"]["position"] = [-1.42 * side[1], 2.21, 3.95 * side[1]]
        }
        // Weights and built date: [component, width, side, z].
        for d in [["1", 0.8, 1, 3.95], ["2", 0.8, -1, -3.95], ["3", 0.5, 1, -3.95], ["4", 0.5, -1, 3.95]] {
            let data = c["side-data-" + d[0]]
            data["size"] = [d[1], 0.31, 0.05]
            data["transform"]["position"] = [-1.42 * d[2], 1.334, d[3]]
        }
        curveLimit(item, NarrowCurveDegrees)
    })
}

// The stock paint schemes go by car type, so the ones for any railroad's boxcars take the stock car too.
func stockCarPaint(definitions) {
    for style in ["oxide-red", "muddy-brown", "mineral-red", "tuscan", "dark-brown", "oxide-brown-red", "near-black"] {
        if definitions._getDefinition("rr/style-" + style) != null {
            definitions.modify("rr/style-" + style, (item) => {
                item["definition"]["carTypeFilter"] = item["definition"]["carTypeFilter"] + ",SM"
            })
        }
    }
}

// stockId: the coach (rr/pb-…) or its stock MoW conversion (rr/mwx-…, own model, same body and length).
// Names are short enough for the lists: the gauge is in the Gauge dropdown.
func shortPullman(definitions, stockId, newId, halfCut, kind, label, gauge) {
    definitions.modifyAs(stockId, newId, (item) => {
        named(item, "Pullman " + kind + ", " + label + gauge[1], "Pullman 1900 open-platform " + kind + ", shortened to " + label + ", " + gauge[2] + " gauge")
        shortenCar(item, halfCut, (19.85 - 2 * halfCut) / 19.85)
    })
}

// The Pn-20 and its tender at one gauge. Ids stay "pn18" (0.1.x saves); the class number is the tractive effort.
func pacific(definitions, gauge) {
    let g = gauge[0]
    tender(definitions, "rr/lt-462-p18", "dibujaron/lt-462-pn18", "Pn-20", gauge)
    definitions.modifyAs("rr/ls-462-p18", "dibujaron/ls-462-pn18" + g, (item) => {
        named(item, "Pn-20 Pacific" + gauge[1], "4-6-2 Steam Locomotive, " + gauge[2] + " gauge (kitbashed P-18, superheated, 200 psi)")
        // Power: as stock (18,000 lbf, 1,662 sq ft, ~750 hp) it was barely above the An-17 (16,900 lbf, ~650 hp).
        // Rebuilt as the fast passenger engine: 180 -> 200 psi scales the published tractive effort to 20,000 lbf,
        // and a superheater (~380 sq ft, counted 1.5x, the usual rule) makes ~2,230 sq ft equivalent. The game's
        // peak power is 0.454 hp per sq ft (TrainMath.CalculatePeakPowerSpeed): ~1,010 hp, between the An-17 and
        // the Kn-35 (~1,360 hp), and its short stroke keeps it to ~45 mph. Price follows (EquipmentPricing).
        let d = item["definition"]
        d["maximumBoilerPressure"] = 200
        d["publishedTractiveEffort"] = 20000
        d["totalHeatingSurface"] = 2230
        // The P-18's JSON uses the legacy tenderIdentifier field, but the game migrates it into the tenders
        // map on load, before this script runs, so retender works as for the others.
        retender(item, [["rr/lt-462-p18", "dibujaron/lt-462-pn18" + g]])
        curveLimit(item, BigLocoCurveDegrees)  // derived from the P-18 it would be 41°
    })
}

// The Gn-16 and its tenders at one gauge.
func prairie(definitions, gauge) {
    let g = gauge[0]
    tender(definitions, "rr/lt-262-g16", "dibujaron/lt-262-gn16", "Gn-16", gauge)
    tender(definitions, "rr/lt-460-t17", "dibujaron/lt-460-an17", "An-17", gauge)
    definitions.modifyAs("rr/ls-262-g16", "dibujaron/ls-262-gn16" + g, (item) => {
        named(item, "Gn-16 Prairie" + gauge[1], "2-6-2 Steam Locomotive, " + gauge[2] + " gauge (kitbashed G-16)")
        retender(item, [["rr/lt-262-g16", "dibujaron/lt-262-gn16" + g], ["rr/lt-460-t17", "dibujaron/lt-460-an17" + g]])
        curveLimit(item, NarrowCurveDegrees)
    })
}

// The Cn-25 and its tender at one gauge.
func consolidation(definitions, gauge) {
    let g = gauge[0]
    tender(definitions, "rr/lt-280-c25", "dibujaron/lt-280-cn25", "Cn-25", gauge)
    definitions.modifyAs("rr/ls-280-c25", "dibujaron/ls-280-cn25" + g, (item) => {
        named(item, "Cn-25 Consolidation" + gauge[1], "2-8-0 Steam Locomotive, " + gauge[2] + " gauge (kitbashed C-25)")
        retender(item, [["rr/lt-280-c25", "dibujaron/lt-280-cn25" + g]])
        curveLimit(item, BigLocoCurveDegrees)
    })
}

// The Kn-35 and its tender at one gauge.
func mikado(definitions, gauge) {
    let g = gauge[0]
    tender(definitions, "rr/lt-282-k35", "dibujaron/lt-282-kn35", "Kn-35", gauge)
    definitions.modifyAs("rr/ls-282-k35", "dibujaron/ls-282-kn35" + g, (item) => {
        named(item, "Kn-35 Mikado" + gauge[1], "2-8-2 Steam Locomotive, " + gauge[2] + " gauge (kitbashed K-35)")
        retender(item, [["rr/lt-282-k35", "dibujaron/lt-282-kn35" + g]])
        curveLimit(item, BigLocoCurveDegrees)
    })
}

// The An-17 at one gauge: the T-17 without its front driver.
func american(definitions, gauge) {
    let g = gauge[0]
    definitions.modifyAs("rr/ls-460-t17", "dibujaron/ls-440-an17" + g, (item) => {
        named(item, "An-17 American" + gauge[1], "4-4-0 Steam Locomotive, " + gauge[2] + " gauge (kitbashed T-17, front driver removed)")
        retender(item, [["rr/lt-460-t17", "dibujaron/lt-460-an17" + g]])
        curveLimit(item, NarrowCurveDegrees)
        // Drivers, as the model has them: the T-17's rear axle at -2.179 and its middle one (0.579: the three aren't
        // evenly spaced) slid 0.40 m forward by src/DriverSlide.cs. offset is the middle of the two.
        let d = item["definition"]
        let drivers = d["wheelsets"][d["mainDriverIndex"]]
        drivers["offset"] = -0.6
        drivers["length"] = 3.158
        drivers["numberOfAxles"] = 2
        // Adhesion: the game slips when tractive effort > weightOnDrivers * friction (0.33 dry at a standstill,
        // ~0.28 at speed), and once slipping the grip falls to 10% of that weight. With the cylinders unchanged
        // (~16,900 lbf), cutting the T-17's 66,000 lb to 2/3 (44,000 lb) slipped at any heavy throttle. The
        // weight goes to the bogie and the remaining drivers instead: 60,000 lb (69% of the engine, normal for
        // a 4-4-0), factor of adhesion ~3.6.
        d["weightOnDrivers"] = 60000
    })
}

// The rest of the kitbash locos and their tenders at one gauge. They also take the Cn-25, Kn-35, Pn-20 and An-17
// tenders of the same gauge, so those must be made at any gauge this is called for.
func otherLocos(definitions, gauge) {
    let g = gauge[0]
    tender(definitions, "rr/lt-260-g24", "dibujaron/lt-260-gn24", "Gn-24", gauge)
    tender(definitions, "rr/lt-2442-l27", "dibujaron/lt-2442-ln27", "Ln-27", gauge)
    tender(definitions, "rr/lt-2100-d46", "dibujaron/lt-2100-dn46", "Dn-46", gauge)
    tender(definitions, "rr/lt-060-s23", "dibujaron/lt-060-sn23", "Sn-23", gauge)

    definitions.modifyAs("rr/ls-260-g24", "dibujaron/ls-260-gn24" + g, (item) => {
        named(item, "Gn-24 Mogul" + gauge[1], "2-6-0 Steam Locomotive, " + gauge[2] + " gauge (kitbashed G-24)")
        retender(item, [["rr/lt-260-g24", "dibujaron/lt-260-gn24" + g]])
        curveLimit(item, NarrowCurveDegrees)
    })
    // The Cn-28: the G-24 with a fourth driver (src/FourthDriver.cs) and 44 in drivers for its 51, a low-speed slugger beside
    // the Cn-25. Same cylinders and pressure, so 23,790 lbf x 51/44 = 27,575; the G-24 publishes its tractive effort, so it has
    // to be set. 108,000 lb on the drivers keeps its grip among the stock engines': factor of adhesion 3.92, where the T-17 has
    // 3.91, the G-16 3.95 and the G-24 4.01. The game's top speed is the drivers' inches plus 5 to 10 mph: ~50.
    definitions.modifyAs("rr/ls-260-g24", "dibujaron/ls-280-cn28" + g, (item) => {
        named(item, "Cn-28 Consolidation" + gauge[1], "2-8-0 Steam Locomotive, " + gauge[2] + " gauge (kitbashed G-24, fourth driver added)")
        retender(item, [["rr/lt-260-g24", "dibujaron/lt-260-gn24" + g]])
        curveLimit(item, BigLocoCurveDegrees)
        let d = item["definition"]
        let drivers = d["wheelsets"][d["mainDriverIndex"]]
        drivers["numberOfAxles"] = 4
        drivers["diameter"] = 1.1176
        d["publishedTractiveEffort"] = 27575
        d["weightEmpty"] = 122000
        d["weightOnDrivers"] = 108000
        d["basePrice"] = 10500
    })
    american(definitions, gauge)
    // The largest kitbash engine: 212,000 lb, about 13% over a D&RG K-36, on five 56 in drivers; ~46,500 lbf as
    // stock (24 x 28 in, 190 psi) against the Kn-35's 35,400, and priced above it as stock (22,000). Real US 3 ft
    // lines ran no Decapods; it's here for drama. Stock wheelbase: 6.0 m rigid, so the big-engine curve limit (the
    // stock D-46 sets 23°). It takes the Kn-35's tender too.
    definitions.modifyAs("rr/ls-2100-d46", "dibujaron/ls-2100-dn46" + g, (item) => {
        named(item, "Dn-46 Decapod" + gauge[1], "2-10-0 Steam Locomotive, " + gauge[2] + " gauge (kitbashed D-46)")
        retender(item, [["rr/lt-2100-d46", "dibujaron/lt-2100-dn46" + g], ["rr/lt-282-k35", "dibujaron/lt-282-kn35" + g]])
        curveLimit(item, BigLocoCurveDegrees)
    })
    // Switcher (release pass, 2026-12-21): the S-23 0-6-0 with its slope-back tender, like the Oahu Railway's
    // 0-6-0s. Stock weight and cylinders (~23,300 lbf, all 130,500 lb on the drivers); 3.35 m rigid, a short engine.
    // The S-23's JSON uses the legacy tenderIdentifier, migrated into the tenders map before this runs.
    definitions.modifyAs("rr/ls-060-s23", "dibujaron/ls-060-sn23" + g, (item) => {
        named(item, "Sn-23 Switcher" + gauge[1], "0-6-0 Steam Locomotive, " + gauge[2] + " gauge (kitbashed S-23)")
        retender(item, [["rr/lt-060-s23", "dibujaron/lt-060-sn23" + g]])
        curveLimit(item, NarrowCurveDegrees)
    })
    // Logging tank engine (release pass, 2026-12-21): the K-28T 2-8-2T narrowed as it is (~28,500 lbf as stock).
    // No tender. Eight coupled drivers on a 4.0 m rigid wheelbase, as the Kn-35, so the big-engine curve limit.
    definitions.modifyAs("rr/ls-282-k28t", "dibujaron/ls-282-kn28t" + g, (item) => {
        named(item, "Kn-28T Logging Tank" + gauge[1], "2-8-2T Steam Locomotive, " + gauge[2] + " gauge (kitbashed K-28T)")
        curveLimit(item, BigLocoCurveDegrees)
    })
    // Articulated (2-4-4-2 Mallet): NarrowGaugeKitbash.dll narrows the rear engine (main body) and the front
    // engine set ("front") separately. The stock L-27 takes most stock tenders; keep the ones we have kitbash versions of.
    definitions.modifyAs("rr/ls-2442-l27", "dibujaron/ls-2442-ln27" + g, (item) => {
        named(item, "Ln-27 Mallet" + gauge[1], "2-4-4-2 Articulated Steam Locomotive, " + gauge[2] + " gauge (kitbashed L-27)")
        retender(item, [["rr/lt-2442-l27", "dibujaron/lt-2442-ln27" + g], ["rr/lt-280-c25", "dibujaron/lt-280-cn25" + g], ["rr/lt-282-k35", "dibujaron/lt-282-kn35" + g], ["rr/lt-462-p18", "dibujaron/lt-462-pn18" + g], ["rr/lt-460-t17", "dibujaron/lt-460-an17" + g]])
        // Derived: 45° for the rear engine, 37° for the front; the articulation is what lets it curve.
        curveLimit(item, 45)
    })
}

// Passenger engines with inside frames only (FrameChoice.InsideOnly): drivers of 1.55 m (A-23) and 1.78 m (A-26) are
// too tall to look right with an outside frame. Stock weight and cylinders; two coupled axles, so the short curve limit.
func passengerLocos(definitions, gauge) {
    let g = gauge[0]
    tender(definitions, "rr/lt-440-a23", "dibujaron/lt-440-an23", "An-23", gauge)
    tender(definitions, "rr/lt-442-a26", "dibujaron/lt-442-an26", "An-26", gauge)
    definitions.modifyAs("rr/ls-440-a23", "dibujaron/ls-440-an23" + g, (item) => {
        named(item, "An-23 American" + gauge[1], "4-4-0 Steam Locomotive, " + gauge[2] + " gauge, inside frames (kitbashed A-23)")
        retender(item, [["rr/lt-440-a23", "dibujaron/lt-440-an23" + g]])
        curveLimit(item, NarrowCurveDegrees)
    })
    definitions.modifyAs("rr/ls-442-a26", "dibujaron/ls-442-an26" + g, (item) => {
        named(item, "An-26 Atlantic" + gauge[1], "4-4-2 Steam Locomotive, " + gauge[2] + " gauge, inside frames (kitbashed A-26)")
        retender(item, [["rr/lt-442-a26", "dibujaron/lt-442-an26" + g]])
        curveLimit(item, NarrowCurveDegrees)
    })
}

func modifyDefinitions(definitions) {
    // Pullman 1900 coach (stock 20 windows, 19.85 m), shortened. halfCut must be a window-post centre and match
    // CarShortener.cs: 16 windows 1.769, 14 windows 2.632, 12 windows 3.4945, 10 windows 4.357.
    // The stock work-car conversion of the coach is cut the same way.
    shortPullman(definitions, "rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-16w-n3", 1.769, "Coach", "53 ft", ThreeFoot)
    shortPullman(definitions, "rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-n3", 3.4945, "Coach", "42 ft", ThreeFoot)
    shortPullman(definitions, "rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-16w-n3", 1.769, "Work Car", "53 ft", ThreeFoot)
    shortPullman(definitions, "rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-n3", 3.4945, "Work Car", "42 ft", ThreeFoot)
    shortPullman(definitions, "rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-16w-3ft6in", 1.769, "Coach", "53 ft", Cape)
    shortPullman(definitions, "rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-12w-3ft6in", 3.4945, "Coach", "42 ft", Cape)
    shortPullman(definitions, "rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-16w-3ft6in", 1.769, "Work Car", "53 ft", Cape)
    shortPullman(definitions, "rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-12w-3ft6in", 3.4945, "Work Car", "42 ft", Cape)
    shortPullman(definitions, "rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-16w-metre", 1.769, "Coach", "53 ft", Metre)
    shortPullman(definitions, "rr/pb-pullman-lw-wood-19xx", "dibujaron/pb-pullman-lw-wood-19xx-12w-metre", 3.4945, "Coach", "42 ft", Metre)
    shortPullman(definitions, "rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-16w-metre", 1.769, "Work Car", "53 ft", Metre)
    shortPullman(definitions, "rr/mwx-pullman-lw-wood-19xx", "dibujaron/mwx-pullman-lw-wood-19xx-12w-metre", 3.4945, "Work Car", "42 ft", Metre)

    // Freight cars and cabooses under 40 ft (trimmed: no Single Dome tank car, steel or USRA cabooses).
    narrowCar(definitions, "hma-hopper-u18")
    narrowCar(definitions, "hm-hopper02")
    narrowCar(definitions, "hmr-hopper03")
    narrowCar(definitions, "tm-tankcar02")
    narrowCar(definitions, "tm-utccicc104")
    narrowCar(definitions, "fm-flatcar03")
    // 35 ft wooden gondola: its stock load space is 1.3 m tall, under the 1.8 m minimum of the game's pulpwood
    // model (rr/loadmodel-pulpwood-40ft), so pulpwood showed as crates (issue #7). 1.9 m is the pulpwood rack's
    // own load space: the pile stands above the sides as on the rack. Other loads (ties, rails, crates) now keep
    // their height instead of being squashed to 1.3 m, and lumber shows as lumber.
    narrowCarLoad(definitions, "gb-gondola3", 1.9)
    narrowCar(definitions, "gs-gondola06")
    narrowCar(definitions, "xm-boxcar05")
    narrowCar(definitions, "xm-sou-class-su-36ft")
    // Skeleton log car (40 ft, just over the cutoff): log industries on a 3 ft map need one to order.
    narrowCar(definitions, "fl-skeleton01")
    narrowCar(definitions, "ne-caboose01")
    lateCaboose(definitions)
    oreGondola(definitions, ThreeFoot)
    oreGondola(definitions, Cape)
    oreGondola(definitions, Metre)
    stockCar(definitions, ThreeFoot)
    stockCar(definitions, Cape)
    stockCar(definitions, Metre)

    // Every loco comes in 3 ft, metre and 3 ft 6 in. The wider two waited until the stock frame bent out past the wheels (0.6.0); before
    // that the narrowed drivers landed in its plates. No 2 ft locos.
    prairie(definitions, ThreeFoot)
    pacific(definitions, ThreeFoot)
    consolidation(definitions, ThreeFoot)
    mikado(definitions, ThreeFoot)
    otherLocos(definitions, ThreeFoot)
    passengerLocos(definitions, ThreeFoot)
    prairie(definitions, Cape)
    consolidation(definitions, Cape)
    mikado(definitions, Cape)
    pacific(definitions, Cape)
    otherLocos(definitions, Cape)
    passengerLocos(definitions, Cape)
    prairie(definitions, Metre)
    consolidation(definitions, Metre)
    mikado(definitions, Metre)
    pacific(definitions, Metre)
    otherLocos(definitions, Metre)
    passengerLocos(definitions, Metre)
    stockCarPaint(definitions)
}
