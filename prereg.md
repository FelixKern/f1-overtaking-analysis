# Preregistration: Overtaken by the Rules? Measuring On-Track Overtaking

Group 27: Karl Phillip Sütering, Samuel Hempelmann, Elias Nicolas Limmer, Felix Maximilian Kern

### Question

Do drivers overtake more often on track under the 2026 Formula 1 regulations than under those of 2022–2025, at the same circuits?

### Hypothesis

- **H1:** At circuits raced in both periods, on-track passes per car-lap (one car driving one lap) are more frequent in 2026 than in 2022–2025.
- **H0:** The rate is the same in both periods, so 2026 has as many passes as the 2022–2025 rates predict (O/E = 1).

### Data source

CSV dump of the [Jolpica F1 database](https://github.com/jolpica/jolpica-f1) with lap-by-lap positions, pit stops and race results for 2018–2026. We use the first dump with all 23 races of 2026 and log its date and SHA256. So far, we have only checked the data and tested the pass count. We have not compared any seasons.

For additional safety car, virtual safety car (VSC) or red flag information we use the official race-control messages from the [FastF1-API](https://github.com/theOehrly/Fast-F1) for the 2022 season and the [OpenF1-API](https://openf1.org) for the seasons 2023–2026 (the FastF1-API needs a key for recent seasons, and OpenF1 starts in 2023).

**Sample.** Grands Prix only (no sprint races), matched by circuit ID, not by race name (e.g., the 2026 “Bahrain GP” was held at Sepang instead of in Bahrain). We use each 2026 race at a circuit also raced in 2022–2025 (expected: 21 of 23) and all 2022–2025 races there on the same track layout, which drops Barcelona 2022 and Marina Bay 2022 (layouts changed in 2023). We exclude races that ran less than half their scheduled laps and races with incomplete lap or pit-stop data.

### Planned analysis

**Outcome.** From lap 2 on (lap 1 is the start), we count for each lap k the pairs of cars that swapped order between the ends of laps k−1 and k. Because we compare pairs, retirements and lapped cars create no false passes. A car is left out on lap k if it pitted on lap k or k−1 (a pit stop is not an overtake) or if lap k is its last lap before retiring. We drop laps under safety car, VSC or red flag (no normal racing) and the first lap after each (restart). After a restart the field is bunched up, so position changes are more likely caused by other factors than the regulations, and races should stay comparable however many safety cars they had. Rate = passes per 100 eligible car-laps (the car-laps left after these rules).

**Effect.** For each circuit c, the pooled 2022–2025 rate r<sub>c</sub> gives the passes expected in 2026: E<sub>c</sub> = r<sub>c</sub> × eligible 2026 car-laps / 100. Summed over circuits, O/E = Σ observed 2026 passes / Σ E<sub>c</sub>, which adjusts for circuit, race length and number of cars. O/E = 1 means no change, 1.25 means 25% more passes than expected and 0.8 means 20% fewer. On the log scale, both are equally far from 1.

**Test.** Two-sided permutation test on |log O/E| (α = 0.05). Under H0 the season does not matter, so we shuffle which race per circuit counts as the 2026 race (10,000 permutations). 95% confidence interval for O/E: bootstrap over circuits (10,000 resamples, seed 42).

### What would prove us wrong

H1 is supported if O/E > 1 with p < 0.05 and refuted if O/E < 1 with p < 0.05 (a significant drop). Otherwise, the result is inconclusive. Since overtaking varies between seasons even without rule changes, we attribute an increase to the new regulations only if the change from 2025 to 2026 is larger than every change between consecutive seasons under the 2022–25 regulations (2022->23, 2023->24, 2024->25), each measured as O/E against the previous season.
