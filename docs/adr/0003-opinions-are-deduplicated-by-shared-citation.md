# Opinions are deduplicated by shared citation, not by case id alone

The spec said to deduplicate opinions by case id, on the assumption that an opinion printed in parallel reporters keeps one id. It does not: the Caselaw Access Project gives each printing its own id (`/us/560/0258-01` is 3641622 and `/l-ed-2d/176/1012-01` is 12449203 for the same opinion). So two files are also treated as one opinion when they share a citation and come from different reporter volumes; the first one fetched is the stored copy and the others resolve to its id. Two files in the same volume that share a citation are kept apart, because they are different opinions that start on the same page.

## Consequences

- The pin cite check still reads the page labels of the reporter the citing opinion cited, since each reporter numbers its pages differently. The gold span offsets are in the stored copy.
- A wrong merge or a missed duplicate can only lose a candidate or leave a duplicate text in the corpus; it cannot produce a gold span that does not match its stored text, because quotes are always located in the stored copy.
- Parallel printings that do not list each other's citation are not detected.
