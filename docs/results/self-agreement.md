# Blind re-label: the reviewer's agreement with itself

Written by `exhibit record-relabel`. Do not edit it by hand: run the command again.

**Self-agreement: 17 of 20 verdicts.** This is the rate at which a model agrees with itself: reviewer `claude-opus-5-5` judged 20 items again, in a fresh context that saw no earlier verdict, with the instructions and the limited context of the review that first judged them. It is not agreement with a person, and no golden item was changed because of it.

| Item | Judged as in | First verdict | Re-label | Agree | In the golden set |
| --- | --- | --- | --- | --- | --- |
| q-4345986 | the third review | keep | keep | yes | yes |
| q-4347401 | the third review | keep | keep | yes | no |
| q-6055376 | the third review | keep | keep | yes | yes |
| q-4340165 | the third review | reject: not-answered | reject: not-answered | yes | no |
| q-6055613 | the third review | reject: not-answered | reject: not-answered | yes | no |
| q-6055473 | the third review | keep | keep | yes | yes |
| q-4342018 | the third review | reject: not-answered | keep | no | no |
| q-6055389 | the third review | keep | keep | yes | yes |
| q-4346641 | the third review | keep | keep | yes | yes |
| q-4340719 | the third review | reject: not-answered | keep | no | no |
| q-6055448 | the second review | reject: fragment | keep | no | yes |
| q-4346160 | the second review | keep | keep | yes | yes |
| q-4341083 | the second review | reject: fragment | reject: fragment | yes | yes |
| q-4342050 | the second review | reject: fragment | reject: fragment | yes | no |
| q-4341388 | the second review | reject: fragment | reject: fragment | yes | yes |
| q-6055627 | the second review | reject: fragment | reject: fragment | yes | yes |
| q-4341807 | the second review | keep | keep | yes | yes |
| q-6055879 | the second review | keep | keep | yes | yes |
| q-4345423 | the second review | reject: fragment | reject: fragment | yes | yes |
| q-4346798 | the second review | keep | keep | yes | yes |

First verdict keep: 10 of 10 agree.

First verdict reject: 7 of 10 agree.
