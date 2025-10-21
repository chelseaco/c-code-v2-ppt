# Research-to-PowerPoint Agent System

## What This Is

A multi-agent system built with Claude Agent SDK that takes any topic and automatically creates a professional PowerPoint presentation with research, charts, tables, and branded styling.

## Architecture: Orchestrator-Workers Pattern

Following Anthropic's ["Building Effective Agents"](https://www.anthropic.com/engineering/building-effective-agents) guidance, this system uses an **orchestrator-workers pattern** where an LLM-driven orchestrator makes decisions and delegates to specialized workers.

### The Agents

1. **Orchestrator Agent** (LLM-driven decision maker)
   - Analyzes the topic and plans the approach
   - Delegates to specialist workers via Task tool
   - Reviews quality of research and slides
   - Decides when to proceed to next step
   - Makes adaptive decisions (e.g., "need more data")

2. **Research Specialist** (Worker)
   - Uses WebSearch and WebFetch to gather current information
   - Focuses on quantitative data for charts
   - Returns structured findings to orchestrator

3. **Slide Designer** (Worker)
   - Transforms research into JSON slide definitions
   - Creates diverse slide types (charts, tables, big numbers)
   - Returns validated JSON to orchestrator

4. **PPTX Generator** (Worker - commented out for now)
   - Will generate PowerPoint file from JSON slides
   - Uses Node.js + pptxgenjs

## Current Implementation

**Main file:** `main.py`

**Key Features:**
- ✅ Real orchestrator that makes decisions (not hardcoded workflow)
- ✅ Uses `ClaudeSDKClient` for session management
- ✅ JSON format instead of YAML (more robust, easier to parse)
- ✅ Research materials saved to session folder
- ✅ Organized output in timestamped session folders
- ✅ Detailed cost breakdown at end
- ✅ Charts require "insight" text (context/explanation)
- ✅ Big numbers require "context" text

**Session Output:**
```
sessions/
└── YYYYMMDD_HHMMSS_topic_name/
    ├── research.md    # Research findings
    └── slides.json    # Slide definitions
```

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

8 types using JSON format:

### 1. TITLE
```json
{
  "type": "title",
  "title": "Main Title Here",
  "subtitle": "Subtitle Here"
}
```

### 2. BULLETS
```json
{
  "type": "bullets",
  "title": "Slide Title",
  "bullets": ["Point 1", "Point 2", "Point 3"]
}
```

### 3. CHART_BAR (with insight)
```json
{
  "type": "chart_bar",
  "title": "Chart Title",
  "data": {
    "labels": ["Q1", "Q2", "Q3"],
    "values": [65, 45, 85]
  },
  "insight": "Key insight explaining what this shows - required!"
}
```

### 4. CHART_PIE (with insight)
```json
{
  "type": "chart_pie",
  "title": "Market Share",
  "data": {
    "labels": ["A", "B", "C"],
    "values": [40, 35, 25]
  },
  "insight": "Key finding from this data - required!"
}
```

### 5. CHART_LINE (with insight)
```json
{
  "type": "chart_line",
  "title": "Growth Trend",
  "data": {
    "labels": ["2020", "2021", "2022", "2023"],
    "values": [30, 45, 60, 75]
  },
  "insight": "What does this trend tell us? - required!"
}
```

### 6. TABLE
```json
{
  "type": "table",
  "title": "Comparison",
  "headers": ["Feature", "Option A", "Option B"],
  "rows": [
    ["Cost", "$100", "$150"],
    ["Speed", "Fast", "Very Fast"]
  ]
}
```

### 7. TWO_COLUMN
```json
{
  "type": "two_column",
  "title": "Comparison",
  "left": {
    "heading": "Before",
    "bullets": ["Point 1", "Point 2"]
  },
  "right": {
    "heading": "After",
    "bullets": ["Point 1", "Point 2"]
  }
}
```

### 8. BIG_NUMBER (with context)
```json
{
  "type": "big_number",
  "title": "Key Metrics",
  "numbers": [
    {"value": "85%", "label": "Satisfaction"},
    {"value": "$2.5M", "label": "Revenue"}
  ],
  "context": "Why these numbers matter - required!"
}
```

## Usage

```bash
# Run the orchestrator
python main.py "Your Topic Here"

# Or interactive mode
python main.py
# Then enter topic when prompted
```

**What Happens:**
1. Orchestrator analyzes the topic
2. Delegates to research specialist → gathers data
3. Reviews research quality (may request more)
4. Delegates to slide designer → creates JSON slides
5. Reviews slide quality and variety
6. Saves research.md and slides.json to session folder
7. Displays detailed cost breakdown

**Output:**
```
sessions/YYYYMMDD_HHMMSS_topic_name/
├── research.md    # Raw research findings with data
└── slides.json    # Array of slide objects
```

## Setup

### Environment Variables (.env)
```
ANTHROPIC_API_KEY=your_key_here
```

### Python Dependencies
```bash
pip install claude-agent-sdk anyio rich
```

### Node.js Dependencies (for future PPTX generation)
```bash
npm install -g pptxgenjs js-yaml
```

## Previous Implementation

The original version (`previous_example/powerpoint_agents_enhanced.py`) used:
- Hardcoded prompt chaining (sequential agents)
- YAML format (fragile)
- Each agent in new session via `query()`
- Files saved to current directory

This has been replaced with the orchestrator-workers pattern in `main.py`.