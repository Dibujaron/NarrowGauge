using System;
using System.Collections.Generic;
using System.Linq;
using Model;
using Model.Definition;
using Model.Definition.Data;
using Track;
using UnityEngine;

namespace Hostler
{
    /// <summary>
    /// Places a cut of cars by definition id, as the game's scripting world.placeTrain does: each
    /// locomotive gets its default tender unless the next id in the list is a tender it accepts.
    /// The spot is searched for: free track near a car, near a game point, or at a location string.
    /// </summary>
    internal static class Spawner
    {
        /// <param name="numbers">Road numbers, one per id ("" or "-" = the game's choice); a tender gets its engine's number + "T".</param>
        public static List<CarDescriptor> Descriptors(IEnumerable<string> ids, bool flip, IList<string> numbers = null)
        {
            var library = TrainController.Shared.ContentLibrary;
            var list = new List<CarDescriptor>();
            List<string> idList = ids.Select(s => s.Trim()).Where(s => s.Length > 0).ToList();
            if (idList.Count == 0) throw new ArgumentException("def= needs at least one definition id");
            for (int i = 0; i < idList.Count; i++)
            {
                string number = numbers != null && i < numbers.Count ? numbers[i].Trim() : "";
                if (number == "-") number = "";
                CarIdent ident = number == "" ? default : new CarIdent(null, number);
                CarIdent tenderIdent = number == "" ? default : new CarIdent(null, number + "T");
                if (!library.TryGetDefinitionInfo(idList[i], out TypedContainerItem<CarDefinition> info))
                    throw new ArgumentException($"No car definition '{idList[i]}'");
                string next = i < idList.Count - 1 ? idList[i + 1] : null;
                if (info.Definition.AcceptsTender(next))
                    list.Add(new CarDescriptor(info, ident, flipped: flip));
                else
                    CarSpawning.AddCarSmart(list, new CarDescriptor(info, ident, flipped: flip), library,
                        tender => new CarDescriptor(tender, tenderIdent, flipped: flip));
            }
            return list;
        }

        /// <summary>
        /// Places the cut at the nearest spot to a car that takes it: from each end of the car, each way along
        /// the track, out in 2 m steps. Each candidate is checked as the game will see it (after the snapshot
        /// round trip PlaceTrain makes), and a placement the game still refuses moves the search on.
        /// </summary>
        public static List<Car> PlaceNearCar(Car car, List<CarDescriptor> descriptors, float length, float maxDistance, out string reason)
        {
            reason = "No free track within reach";
            var candidates = new List<(float d, Location loc)>();
            foreach (Location end in new[] { car.LocationA, car.LocationB })
            {
                if (!end.IsValid) continue;
                foreach (Location start in new[] { end, end.Flipped() })
                {
                    for (float d = 2f; d <= maxDistance; d += 2f)
                    {
                        Location candidate;
                        try { candidate = AsGameSees(Graph.Shared.LocationByMoving(start, d, checkSwitchAgainstMovement: true)); }
                        catch (Exception) { break; }
                        if (TrainController.Shared.CanPlaceAt(candidate, length + 1f, null, out string why))
                        {
                            candidates.Add((d, candidate));
                            break;
                        }
                        reason = why;
                    }
                }
            }
            foreach (var (_, loc) in candidates.OrderBy(c => c.d))
            {
                try { return Place(loc, descriptors); }
                catch (Exception ex) { reason = (ex.InnerException ?? ex).Message; }
            }
            return null;
        }

        /// <summary>The location after the snapshot round trip that PlaceTrain puts it through.</summary>
        public static Location AsGameSees(Location loc) => Graph.Shared.MakeLocation(Graph.CreateSnapshotTrackLocation(loc));

        public static bool TryAtPoint(Vector3 gamePoint, float length, out Location location, out string reason)
        {
            location = default;
            if (!Graph.Shared.TryGetLocationFromGamePoint(gamePoint, 10f, out Location raw))
            {
                reason = "No track within 10 m of that point";
                return false;
            }
            Location found = AsGameSees(raw);
            foreach (Location candidate in new[] { found, found.Flipped() })
            {
                if (TrainController.Shared.CanPlaceAt(candidate, length + 1f, null, out reason))
                {
                    location = candidate;
                    return true;
                }
            }
            TrainController.Shared.CanPlaceAt(found, length + 1f, null, out reason);
            return false;
        }

        public static bool TryAtLocationString(string text, float length, out Location location, out string reason)
        {
            location = default;
            if (!Graph.Shared.TryResolveLocation(text, out Location found))
            {
                reason = $"Can't read location '{text}'";
                return false;
            }
            location = AsGameSees(found);
            return TrainController.Shared.CanPlaceAt(location, length + 1f, null, out reason);
        }

        public static List<Car> Place(Location location, List<CarDescriptor> descriptors)
        {
            TrainController tc = TrainController.Shared;
            tc.PlaceTrain(location, descriptors);
            return tc.LastPlacedTrain ?? throw new InvalidOperationException("The game placed no cars");
        }

        /// <summary>
        /// Moves cars already on the railroad to a location as one cut, front to rear in the order given, keeping their
        /// numbers, paint, wear and loads. No handbrakes are set.
        /// </summary>
        public static List<Car> Move(string locationText, List<Car> cars, List<bool> flips, out string reason)
        {
            TrainController tc = TrainController.Shared;
            if (!Graph.Shared.TryResolveLocation(locationText, out Location found))
            {
                reason = $"Can't read location '{locationText}'";
                return null;
            }
            Location loc = AsGameSees(found);
            List<CarDescriptor> descriptors = cars.Select((c, i) => { CarDescriptor d = c.Descriptor(); d.Flipped = flips[i]; return d; }).ToList();
            if (!tc.CanPlaceAt(loc, TrainController.ApproximateLength(descriptors) + 1f, cars, out reason)) return null;
            // PlaceTrain keeps a car that already exists as it is and ignores the descriptor's Flipped, so turn it here.
            for (int i = 0; i < cars.Count; i++)
                if (cars[i].FrontIsA == flips[i]) cars[i].Reverse();
            tc.PlaceTrain(loc, descriptors, cars.Select(c => c.id).ToList(), 1f, Game.Messages.PlaceTrainHandbrakes.None);
            return tc.LastPlacedTrain ?? throw new InvalidOperationException("The game placed no cars");
        }
    }
}
