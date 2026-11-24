
## Public native execution interface (revision c)

Send an environment command consisting of the literal prefix "freecad " followed by one JSON object with operation and optional arguments (default {}). No shell quoting around the JSON is needed. Requests are bounded to 70,000 characters. Return code 0 means JSON success in stdout. Invalid JSON, unknown/private operations, wrong arguments and illegal paths return 64 with stderr. Missing/binary/oversized public files or invalid document/object state return 2. Correct the request and continue in the same session. Actual transport, observer, process, IO or source-integrity failures invalidate the run.

read_public is available before opening CAD. It reads only an ordinary UTF-8 file under this task's environment/public, maximum 131072 bytes. Paths must be literal and relative; absolute paths, dot/dot-dot components, empty components, NUL, backslashes, symlinks and hardlinks are rejected. It returns path, text, bytes, encoding and sha256 checked against pinned public inputs. It cannot access evaluator/reference code or sealed evidence. Binary FCStd is inspected through the GUI.

Read the controlling original sources with these complete environment commands:

~~~text
freecad {"operation":"read_public","arguments":{"path":"source/authority.md"}}
freecad {"operation":"read_public","arguments":{"path":"source/approved_controls.csv"}}
freecad {"operation":"read_public","arguments":{"path":"source/accepted_support_observations.csv"}}
freecad {"operation":"read_public","arguments":{"path":"source/provisional_import.csv"}}
freecad {"operation":"read_public","arguments":{"path":"source/release_contract.json"}}
freecad {"operation":"read_public","arguments":{"path":"tools/export_release.py"}}
~~~

All other operations and complete examples follow. Edit examples illustrate syntax, not solution values; derive values from original sources and actual observations.

~~~text
freecad {"operation":"open_source","arguments":{}}
freecad {"operation":"observe","arguments":{}}
freecad {"operation":"edit_property","arguments":{"object":"Bridge","property":"Placement.Base.x","value":0}}
freecad {"operation":"edit_expression","arguments":{"object":"Support1","property":"Height","expression":"Deck.Placement.Base.z - Placement.Base.z"}}
freecad {"operation":"save","arguments":{}}
freecad {"operation":"close","arguments":{}}
freecad {"operation":"open_output","arguments":{}}
freecad {"operation":"export","arguments":{}}
~~~

open_source opens the inherited FCStd through the real GUI and saves a working copy. observe returns live objects, properties, expressions, geometry, document state and Qt rows/widgets. edit_property and edit_expression select actual native controls, enter values and check readbacks. save recomputes, saves through GUI and checks the stable saved hash. close verifies empty document state; save first. open_output reopens the saved release. Opening requires no active document.

export saves/closes/reopens, independently measures native geometry and exports original STEP/CSV/report formats plus factual DECISIONS.md. It does not repair CAD, requires valid geometry and closes the document. Existing exports are preserved; export after completing edits. There is no arbitrary shell, file upload or native-document mutation API.

The object argument is an internal name or unique AssetId from observe. Supported properties: Placement.Base.x/y/z, Placement.Rotation.Angle, Length, Width, Height, SurveyId where present. Numeric values use mm or degrees, must be finite within +/-10000000 and at most two decimal places (native editor precision); solid dimensions must be positive, angles within +/-180, SurveyId must be OBS-NNN. These input constraints do not change scientific tolerances. Expression targets: Support1-Support4 and FrontOpening where present. Allowed dimension syntax: + - * / ( ), numbers, mm, and native references Connector, Deck, Placement, Base, Length, Height, x, z; no executable code.

Workflow: read the five source files; open_source; observe; edit/inspect; save; close; open_output; observe persistence; export. All six original deliverables, scientific predicates, 2400-second author and 300-second cold-verifier budgets remain unchanged. The cold verifier independently checks native/STEP/report geometry and performs real GUI deck +10 mm, fixed feet/all four moving seats, restoration and save/reopen.
