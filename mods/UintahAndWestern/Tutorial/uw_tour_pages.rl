// The tour's pages. Cars are found by road number (src/Progression.cs, RoadNumbers and FreightBlock).

from railroader import world
import uw

var ARROW_COLOR = "#72cc3e"

class State {
    var arrow = null
}
var state = State()

func clearArrow(ui) {
    if (state.arrow != null) {
        ui.removeArrowOverlay(state.arrow)
        state.arrow = null
    }
}

// Aim the overhead camera at a place, with the arrow `height` meters above it.
func show(ctx, position, distance, tilt, heading, height) {
    clearArrow(ctx.ui)
    state.arrow = ctx.ui.addArrowOverlay(Vector3(position.x, position.y + height, position.z), ARROW_COLOR)
    uw.show(position.x, position.y, position.z, distance, tilt, heading)
}

func placeButton(ctx, title, position, distance, tilt, heading) {
    ctx.button(title, () => { show(ctx, position, distance, tilt, heading, 12) })
}

// The car may have moved since the last page, or been sold.
func carButton(ctx, title, number, distance, tilt, heading) {
    ctx.button(title, () => {
        var position = uw.carPosition(number)
        if (position != null) {
            show(ctx, position, distance, tilt, heading, 7)
        }
    })
}

func findCar(number) {
    for car in world.getCars(null) {
        if (car.roadNumber == number && car.properties["owned"]) {
            return car
        }
    }
    return null
}

var chapter = {
    "id": "tour",
    "title": "Welcome to the Uintah & Western",
    "build": (builder) => {
        builder.page("welcome", (ctx) => {
            clearArrow(ctx.ui)
            ctx.say("""
                ## Myton, Utah, 1903

                After years of losses, the old management is out, and the Uintah & Western is finally ours to run. Unfortunately, it's in bad shape; they tore out most of the sidings to keep the main line running, most of the engines need work, and there's only $2,000 in the bank. But copper is flowing once again from the big mine at Dyer, so we've got to find a way to keep things moving until we have the resources to make things right. Let's see what we have to work with.

                We're currently at Myton, the hub of the railroad, about halfway along the line. It has the main yard, the shops, and our company offices. Wellington, where we connect with the Rio Grande Western, is 85 miles to the west. The mine at Dyer is 90 miles to the east.

                The buttons on each page move the overhead camera, and you can return to first person at any time with `1`.
            """)
            ctx.say("""
                _This tour assumes you already know how to play Railroader. The basics are covered in the tutorial at East Whittier and in the Guide (`F1`)._
            """)
            ctx.nextPageButton()
        })

        builder.page("engines", (ctx) => {
            clearArrow(ctx.ui)
            ctx.say("""
                ## Engines

                The railroad has five engines, and four of them are here at Myton.

                *No. 6* and *No. 7* are Gn-24 class Moguls. They're our best freight engines, and each one can handle about four loaded ore cars on our grades. No. 6 is in decent condition. No. 7 is inside the shop building; it's seen better days. The men would love to overhaul it, but they haven't had the parts.
            """)
            carButton(ctx, "Show No. 6", "6", 45, 30, 60)
            carButton(ctx, "Show No. 7", "7", 60, 35, 60)

            ctx.say("""
                *No. 4* and *No. 5* are An-17 class Americans. They're usually used on the daily passenger train, or for lighter work. No. 5 is inside the roundhouse.
            """)
            carButton(ctx, "Show No. 4", "4", 45, 30, 60)
            carButton(ctx, "Show No. 5", "5", 60, 35, 60)

            ctx.nextPageButton()
        })

        builder.page("cars", (ctx) => {
            clearArrow(ctx.ui)
            ctx.say("""
                ## Cars at Myton

                These four empty ore cars are already waybilled to the mine at Dyer.
            """)
            carButton(ctx, "Show the ore cars", "602", 60, 35, 60)

            ctx.say("""
                We also have two cabooses, and two coaches for the passenger train.
            """)
            carButton(ctx, "Show the cabooses", "51", 50, 35, 60)
            carButton(ctx, "Show the coaches", "20", 60, 30, 60)

            ctx.say("""
                The work train already has some ballast, ties and rail loaded. We'll need it; the main line is in bad shape in some places, and the crews have to go slow. The worst spots are the long trestle in Gate Canyon and the bridge at Fort Duchesne, where trains are down to 10 mph.
            """)
            carButton(ctx, "Show the work train", "W1", 60, 35, 60)

            ctx.say("""
                Most of our other freight cars are at Wellington.
            """)
            ctx.nextPageButton()
        })

        builder.page("dyer", (ctx) => {
            clearArrow(ctx.ui)
            ctx.say("""
                ## Dyer

                Dyer is at the eastern end of the railroad, at an elevation of 9,800 feet. The copper mine here is the reason the railroad was built, and for now its ore is our main source of income.
            """)
            carButton(ctx, "Go to Dyer", "606", 110, 55, 240)

            ctx.say("""
                The ore goes to the Mount Royal Smelter at Wellington. We already have a Tier 1 contract with the smelter, which calls for about four cars of ore a day. The contract covers the mine as well, so there isn't a separate one here.

                Four loaded ore cars are ready to go to the smelter. All of our ore cars are already waybilled for captive service between the mine and the smelter.
            """)
            ctx.nextPageButton()
        })

        builder.page("vernal", (ctx) => {
            clearArrow(ctx.ui)
            ctx.say("""
                ## Vernal

                Vernal is the largest town in the basin, and it's the end of passenger service for now. Passenger trains can run the 129 miles between here and Wellington, and there's a wye at Vernal to turn them. The line beyond here to Dyer only carries freight.
            """)
            placeButton(ctx, "Go to Vernal", Vector3(44981.5, 1629.7, 29024.4), 130, 35, 60)

            ctx.say("""
                Once we have the resources, we think there might be enough traffic to support branch lines to Hanna and Moon Lake, and those could support passenger service as well.
            """)
            ctx.nextPageButton()
        })

        builder.page("wellington", (ctx) => {
            clearArrow(ctx.ui)
            ctx.say("""
                ## Wellington

                Wellington is at the western end of the railroad, and it's where we connect with the Rio Grande Western.

                We're paid for each car of ore when it's unloaded at the Mount Royal Smelter.
            """)
            placeButton(ctx, "Show the smelter", Vector3(-58000, 1658.3, -72120), 230, 40, 60)

            ctx.say("""
                The yard is where we trade freight with the Rio Grande Western, and it's where most of our boxcars, hoppers and tank cars are kept.
            """)
            carButton(ctx, "Show the yard", "101", 130, 40, 60)

            ctx.say("""
                *No. 10* is a Gn-16 class Prairie. It's the oldest and smallest of our engines, and it's used to switch the yard.
            """)
            carButton(ctx, "Show No. 10", "10", 45, 30, 60)

            ctx.say("""
                There's nowhere to buy narrow gauge equipment yet. Samuel Ewing, a local engineer, has offered to convert standard gauge engines and cars for us, and he could usually deliver them within a day or two, but he needs a workshop first. It's listed as the *Ewing Locomotive Works* in the "Milestones" tab of the Company window. Once it's open, he'll also buy equipment we no longer need.
            """)
            placeButton(ctx, "Show the site for the workshop", Vector3(-56020, 1641, -72917), 160, 35, 60)
            ctx.nextPageButton()
        })

        builder.page("first-steps", (ctx) => {
            clearArrow(ctx.ui)
            ctx.say("""
                ## Where to Start

                It's up to you how to run the railroad. If you'd like some ideas, these are a few things that need attention.

                *Track repairs.* The work train can fix the damaged spots on the main line, and ore trains have to cross all of them. You can see where they are by turning on "Track Condition" in the map window (`M`).
            """)
            carButton(ctx, "Show the work train", "W1", 60, 35, 60)

            ctx.say("""
                *An overhaul for No. 7.* The shops have already started on repairs, but they won't begin an overhaul until it's ordered. That's done with the Repair Destination in the "Equipment" tab of its inspector.
            """)
            carButton(ctx, "Show No. 7", "7", 60, 35, 60)

            ctx.say("""
                *Repair parts for Myton.* The shops finally have enough parts on hand to overhaul No. 7, but the rest of our equipment will need work too. Boxcar No. 101 at Wellington is waybilled to the General Transfer Dock to load more, and then to Myton. A full car of parts costs about $1,800, so it would take most of the $2,000 we have in the bank.
            """)
            carButton(ctx, "Show boxcar No. 101", "101", 60, 35, 60)

            ctx.say("""
                *A workshop for Ewing.* We can't buy any equipment until it's built. It costs $2,500 and takes four carloads of building supplies, which arrive on the Rio Grande Western and are hauled from the General Transfer Dock to the site in our own boxcars. There's room there for two cars at a time. No. 10 can do that without leaving Wellington, and we don't need the work train.
            """)
            placeButton(ctx, "Show the site", Vector3(-56020, 1641, -72917), 160, 35, 60)

            ctx.say("""
                *New contracts.* There are customers all along the line, and they're listed in the "Locations" tab of the Company window. The old management left us with enough cars to serve every current customer at Tier 1. Higher tiers will need more cars, and we can order those once Ewing's workshop is open.
            """)

            // Next is there from the start: these take a while, and nobody has to do them.
            ctx.nextPageButton()

            var seven = findCar("7")
            var boxcar = findCar("101")
            ctx.parallelGoals((ctx) => {
                if (seven != null) {
                    ctx.goal("Order an overhaul for No. 7", null,
                        ctx.conditionPropertyEquals(seven.id, "ops.repair-dest", {"id": "uw-myton-shops.engine-repair", "tag": "overhaul"}))
                }
                ctx.goal("Sign a contract with a customer", null, () => { return uw.contracts() > 0 })
                if (boxcar != null) {
                    ctx.goal("Load boxcar No. 101 with repair parts", null, () => { return boxcar.getLoadPercent("rr/repair-parts") > 0.95 })
                }
            })
        })

        builder.page("docks", (ctx) => {
            clearArrow(ctx.ui)
            ctx.say("""
                ## The Transfer Docks

                The Rio Grande Western is standard gauge and we're narrow gauge, so their cars can't run on our track. Freight has to be moved between their cars and ours at the _transfer docks_ in Wellington. There are four of them.

                The *General Transfer Dock* handles most of what the towns along the line buy and sell. Merchandise and supplies come in here, and grain, wool, gilsonite and lumber go out.
            """)
            placeButton(ctx, "Show the general dock", Vector3(-56840, 1647, -72657), 110, 40, 60)

            ctx.say("""
                The *Liquid Transfer* is for oil, which goes out on the line in our tank cars.
            """)
            placeButton(ctx, "Show the liquid dock", Vector3(-56717, 1645.8, -72699), 100, 40, 60)

            ctx.say("""
                The *Bulk Transload* is for coal, ballast and anything else that can be dumped from a hopper.
            """)
            placeButton(ctx, "Show the bulk dock", Vector3(-56600, 1644.8, -72740), 110, 40, 60)

            ctx.say("""
                The *Livestock Transfer* takes the cattle and sheep we bring in from the stock pens.
            """)
            placeButton(ctx, "Show the livestock dock", Vector3(-56444, 1643.5, -72794), 110, 40, 60)

            ctx.nextPageButton()
        })

        builder.page("home-fleet", (ctx) => {
            clearArrow(ctx.ui)
            ctx.say("""
                ## The Home Fleet

                The Rio Grande Western can't send us any cars, so all of our freight moves in cars that we own. We call them the _home fleet_:

                - When a customer orders a car, one of our spare cars is waybilled to them.
                - Freight for our customers arrives on the Rio Grande Western's daily train and is held at the transfer docks. Our empty cars are waybilled there to load it.
                - After a car is unloaded, it's waybilled to the next order. If there aren't any orders, it stays where it is until there's one it can fill.
                - We're paid when a load is delivered. There's no payment for moving empty cars.

                Cars in captive service, such as the ore cars, aren't used for other orders.

                You can check whether we have enough cars in the Company window (`I`). Find the Wellington Interchange in the "Locations" tab and look at "Fleet Status".
            """)
            ctx.nextPageButton()
        })

        builder.page("passengers", (ctx) => {
            clearArrow(ctx.ui)
            // The Railroad Hotel mod's rules for this map (railroad-hotel.json): change the hours here if they change there.
            ctx.say("""
                ## Passengers and the Railroad Hotel

                Passengers back east usually won't put up with a trip longer than four hours, but out here in the west, they're a bit more tolerant; they'll stay aboard for up to eight hours.

                The railroad also has its own hotel, across the street from the depot at Myton, which helps on longer trips:

                - Passengers who stay on the train while it stops at Myton get a meal, and that gives them up to four more hours.
                - Passengers who change trains at Myton can stay the night. They'll wait up to 24 hours for their next train, so it can be the next day's.
            """)
            placeButton(ctx, "Show the hotel", Vector3(-68.6, 1549.8, -65.1), 75, 30, 290)

            ctx.endChapterButton()
        })
    }
}

export chapter
export clearArrow
