# Jama loader

One-way sync of the repository's analysis records into the LionDriver Jama project (Jama Connect REST v1). The
repository stays the source of truth: every section the loader writes says so, and edits made in Jama do not come back.

```bash
tools/jama/sync_jama.py fmea --dry-run   # what would change
tools/jama/sync_jama.py fmea             # create or update
tools/jama/sync_jama.py fmea --prune     # also delete rows whose record left the repository
tools/jama/sync_jama.py dfa              # the dependent failure analysis
tools/jama/sync_jama.py hatara           # the HATARA interactions and overview
tools/jama/sync_jama.py fta              # the fault trees of WP-A-04
tools/jama/sync_jama.py stpa             # the STPA of WP-A-05
python3 tools/jama/test_sync.py          # offline tests, run in CI
```

`JAMA_URL` (default `https://qqxzv.jamacloud.com`) and `JAMA_PROJECT` (default 69) choose the target. Set `JAMA_USER` and
`JAMA_PASSWORD`, or `JAMA_TOKEN`; in a Claude Code cloud session with a saved network secret for the Jama host, set none
of them and the proxy adds the credential.

## What it does

- Records are matched to Jama items by the ID at the start of the item name (`SFM-001.C1 · …`), so a re-run updates
  items instead of duplicating them. A run with nothing changed in the repository changes nothing in Jama.
- Fields are compared as Jama stores them (it unescapes HTML entities, writes `<br>` as `<br />` and drops empty
  fields). Only the component page names the commit, so a later run touches only the records that changed.
- It adds a "Relate" link from a record to every ID it references that exists in the project (another synced record,
  or any item named `<ID> · …` or carrying that external ID). References with no Jama item are listed at the end.
- It deletes nothing unless `--prune` is given, and then only items inside the sets it syncs.

## Sources

| Source | Jama section | Rows |
|---|---|---|
| `fmea` | Failure Mode and Effects Analyses (FMEA): System FMEA, Software FMEA, DFMEA, PFMEA | one FMEA item per cause (the worksheet row) |
| `dfa` | Dependent Failure Analysis (DFA): initiators, measures, open items | one Risk item per DFI, one Safety Mechanism per DM, one Check Item per DOI |
| `fta` | Fault Tree Analysis (FTA): one set per safety goal's tree | one Risk item per top event, gate and event |
| `stpa` | System-Theoretic Process Analysis (STPA): UCAs, loss scenarios, controller constraints, control actions and feedback | one Risk item per UCA and per loss scenario, one Text item per constraint, control action and feedback |
| `hatara` | Hazard and Threat Analysis and Risk Assessment (HATARA): Safety–Security Interactions | one Risk item per interaction IX-nn |

FMEA mapping ([`fmea_source.py`](fmea_source.py)): S, O and D fill the FMEA type's lookups; Jama computes its own risk
level and RPN, so the AIAG-VDA Action Priority of the project's rating tables is at the head of each item's notes. The
mitigated S/O/D are the revised ratings of a completed action, where the analysis records them. Links go to the linked
failure mode's rows, to the WP-C-03 hazards through [`hara-mapping.yaml`](../../assurance/08-analyses/fmea/hara-mapping.yaml),
and to the function's requirements where Jama has them. The FMEA requirements `FSR-0xx` come from `fsc.yaml` and have
no counterpart among the WP-C-04 `FSR-NN.NN` in Jama, so they stay text.

DFA mapping ([`dfa_source.py`](dfa_source.py)), from `dfa.yaml`: the component page is the overview, a matrix of the
ASIL decompositions against the initiators, coloured by each initiator's assessment, then why each decomposition is not
accepted and the coupling categories. Initiators link to their measures, open items to the measures and initiators they
affect. The decomposed `FSR-0xx` are FSC numbers with no Jama item, so they stay text. The fault-tree AND-gate check and
its shared-resource map (`assurance/08-analyses/dfa`) are not loaded.

HATARA mapping ([`hatara_source.py`](hatara_source.py)), from `assurance/02-concept/hatara/hatara_model.py`: the
component page is the overview, the hazard × threat matrix (header colour the TARA risk, shaded where WP-C-09 §3 links
the pair, chips for the interactions that tie both), the interaction table with each card's derived status, then how
the section follows the HATARA method. Each interaction links to the records it ties that Jama holds; `CSR-C-nn`,
`DS-nn`, `GAP-nn` and `LS-nn` are not in Jama and stay text.

FTA mapping ([`fta_source.py`](fta_source.py)), from the text trees of WP-A-04 through `fta_diagrams.py` and
`fta_cutsets.py`: the component page is the overview, per goal its size and its minimal cut sets by number of basic
events, with the single points; each set's page lists its tree's computed minimal cut sets. Gates link to their inputs
(a transfer to the gate it names, in whichever tree defines it), each top event to its safety goal, and events and
gates to the FMEA causes that realise them (`fta-fmea-map.yaml`).

STPA mapping ([`stpa_source.py`](stpa_source.py)), from WP-A-05 and `stpa-map.yaml` through the repository's
`fig_a05_stpa.py`: the component page is the overview, the controller × UCA-type matrix with each UCA coloured by the
worst status of its loss scenarios, then the losses, hazards (with UCA and scenario counts), system-level constraints
and controllers. The STPA hazards are the HARA hazards, so they link to the WP-C-03 hazard items (H-STPA-1 is H-09)
and are not loaded again. Loss scenarios link to their UCAs, hazards, fault-tree events, the FMEA causes of their
failure modes and their TSRs; UCAs to their hazards and the UCA they refine; constraints to their UCAs.

Not yet loaded: FMEDA (needs a Jama item type with λ, distribution and DC fields, created by a Jama admin).
