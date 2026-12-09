# Execution paths

## Analysis

```mermaid
flowchart TD
  A["Fixture or manual sync"] --> B["Validate snapshot"]
  B --> C["SQLite history"]
  C --> D["Classify request"]
  D --> E{"Read operation"}
  E --> F["Compare snapshots"]
  E --> G["Inspect work and PRs"]
  E --> H["Trace requirement impact"]
  F --> I["Compute evidence"]
  G --> I
  H --> I
  I --> J{"Selected provider"}
  J --> K["Authored replay"]
  J --> L["OpenAI evidence tool"]
  J --> M["Local rules"]
  K --> N{"Validate output"}
  L --> N
  M --> N
  N -->|"Recoverable, two retries maximum"| J
  N -->|"Invalid or unavailable"| O["Validated local fallback"]
  N -->|"Valid"| P["Show evidence and log run"]
  O --> P
```

## Decision boundary

```mermaid
flowchart TD
  A["Review proposed change"] --> B{"Submit for approval?"}
  B -->|"No"| C["Leave project unchanged"]
  B -->|"Yes"| D["Persist snapshot ID and diff"]
  D --> E["Edit and record rationale"]
  E --> F{"Owner decision"}
  F -->|"Reject"| G["Audit rejection"]
  F -->|"Approve"| H{"Current and valid?"}
  H -->|"No"| I["Block execution"]
  H -->|"Yes"| J{"Workspace"}
  J -->|"Demo"| K["Commit snapshot and audit together"]
  J -->|"Connected"| L["Audit only"]
```
