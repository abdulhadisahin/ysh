# YSH Roadmap

## Guiding principle

Work proceeds only from confirmed engineering and product requirements. Each
phase preserves the existing technology and architecture constraints: Python
3.14, Windows, Tkinter, SQLite, offline operation, Repository Pattern, Service
Layer, and Clean Architecture.

## Phase 1 — Project understanding and foundation

- [x] Record project constraints and development rules.
- [x] Document architectural boundaries and responsibilities.
- [ ] Review the existing project structure and any supplied requirements.
- [ ] Confirm supported engineering calculation domains and terminology.
- [ ] Confirm units, assumptions, precision, rounding, and validation policy.

## Phase 2 — Requirement definition

- [ ] Define each calculation workflow, required inputs, outputs, and error
  conditions.
- [ ] Define calculation traceability and any persistence requirements.
- [ ] Define the required Windows user workflows and acceptance criteria.
- [ ] Confirm data-retention and local database requirements.

## Phase 3 — Domain and application design

- [ ] Specify domain concepts and engineering calculation rules.
- [ ] Specify service-layer use cases and their input/output contracts.
- [ ] Specify repository abstractions needed by the confirmed use cases.
- [ ] Review the design for SOLID compliance and architecture boundaries.

## Phase 4 — Implementation

- [ ] Implement confirmed domain behavior.
- [ ] Implement services and repository abstractions.
- [ ] Implement SQLite repository infrastructure.
- [ ] Implement Tkinter workflows using the service layer.
- [ ] Add validation, error handling, and user feedback required by the
  confirmed workflows.

## Phase 5 — Verification and release readiness

- [ ] Verify engineering calculations against approved examples.
- [ ] Verify persistence and offline operation.
- [ ] Verify critical workflows on supported Windows environments.
- [ ] Review code for PEP 8, type hints, public API docstrings, duplication,
  and architectural compliance.
- [ ] Prepare installation, operation, and maintenance documentation.

## Current status

The phases above are the original planning outline and are kept for reference.
Implementation is complete for the V2 Final scope (release tag `D243-V2-FINAL`);
work since then is on `feature/visual-identity`.

Done since V2 Final:

- [x] Visual identity, header/sidebar and result-panel polish.
- [x] ASME B36.19M SCH 10S and SCH 5S pipe standards; standards renamed to
  "EN 10220 / ISO 4200" and "ASME B36.19M SCH 10S / 5S" (legacy names still resolve).
- [x] Library values with references: 304L 180 MPa and 316L 190 MPa (EN 10216-5),
  ASME DN125 outside diameter 141.3 mm; sources shown in the formula view.
- [x] Formula view lists D → Di → σallow → s0 → b → c → s.

Open:

- [ ] Independent verification of ASME B36.19M values for DN350–DN600 and of the
  latest B36.19 edition; line-by-line check of the EN 10220 wall tables.
- [ ] Excel-vs-application regression cases for tabs 1–4 (iterative tabs with a
  stated tolerance).
- [ ] "Formül" button on every calculation page (done for Pipe Design).
- [ ] User manual built on the README.
- [ ] Public docstrings: about 400 public classes/functions still have none.
