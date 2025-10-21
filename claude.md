# Research-to-PowerPoint Agent System

## What This Is

A multi-agent system built with Claude Agent SDK that takes any topic and automatically creates a professional PowerPoint presentation with research, charts, tables, and branded styling.

## How It Works

The system uses 4 agents in sequence:

1. **Orchestrator Agent** - Controls the workflow
2. **Research Agent** - Uses WebSearch and WebFetch to find current information
3. **Slide Markdown Creator** - Converts research into YAML slide definitions
4. **PPTX Generator** - Creates the PowerPoint file using Node.js + pptxgenjs

## Current Implementation

Located in: `previous_example/powerpoint_agents_enhanced.py`

**Flow:**
- Each agent uses `query()` from Claude Agent SDK
- Research data passed as text between agents
- Slide definitions saved to markdown file with YAML blocks
- Node.js script generated and executed to create PPTX
- Costs tracked and reported at end

## Brand Styling

Defined in `.claude/skills/brand-guidelines.md`

### Colors
- **Navy Blue** #050F24 - Headers, body, backgrounds
- **Gold** #BB934D - Accents, highlights
- **Cream White** #FAF8F5 - Backgrounds, light text
- **Sand** #B4AD93 - Supporting text
- **Beige** #EAE0CF - Alternate backgrounds

### Fonts
- **Marcellus** - Headers (36-44pt titles, 24-28pt sections)
- **DM Sans** - Body text (16-18pt body, 14pt captions)

### Design Rules
- Gold used sparingly
- 30-40% white space
- Max 4-5 bullets per slide

## Supported Slide Types

8 types using YAML format:

### 1. TITLE
```yaml
title: Main Title Here
subtitle: Subtitle Here
```

### 2. BULLETS
```yaml
title: Slide Title
bullets:
  - Point 1
  - Point 2
```

### 3. CHART_BAR
```yaml
title: Chart Title
chart_type: bar
data:
  labels: ["Q1", "Q2", "Q3"]
  values: [65, 45, 85]
description: Brief description
```

### 4. CHART_PIE
```yaml
title: Market Share
chart_type: pie
data:
  labels: ["A", "B", "C"]
  values: [40, 35, 25]
```

### 5. CHART_LINE
```yaml
title: Growth Trend
chart_type: line
data:
  labels: ["2020", "2021", "2022"]
  values: [30, 45, 60]
```

### 6. TABLE
```yaml
title: Comparison
table:
  headers: ["Feature", "Option A", "Option B"]
  rows:
    - ["Cost", "$100", "$150"]
    - ["Speed", "Fast", "Very Fast"]
```

### 7. TWO_COLUMN
```yaml
title: Comparison
left_column:
  heading: "Before"
  bullets: ["Point 1", "Point 2"]
right_column:
  heading: "After"
  bullets: ["Point 1", "Point 2"]
```

### 8. BIG_NUMBER
```yaml
title: Key Metrics
big_numbers:
  - number: "85%"
    label: "Satisfaction"
  - number: "$2.5M"
    label: "Revenue"
```

## Usage

```bash
# Run the system
python previous_example/powerpoint_agents_enhanced.py "Your Topic"

# Or with explicit topic
python previous_example/powerpoint_agents_enhanced.py
# Then enter topic when prompted
```

**Output:**
1. Research findings printed to console
2. Slide structure created
3. Markdown file saved: `slides_Your_Topic.md`
4. PowerPoint file created: `Your_Topic.pptx`
5. Cost breakdown displayed

## Setup

### Environment Variables (.env)
```
ANTHROPIC_API_KEY=your_key_here
```

### Python Dependencies
```bash
pip install claude-agent-sdk anyio rich
```

### Node.js Dependencies
```bash
npm install -g pptxgenjs js-yaml
```