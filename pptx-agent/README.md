# PPTX Agent

Multi-agent system for creating professional PowerPoint presentations from research.

## Structure

```
pptx-agent/
├── .claude/                    # Agent configuration
│   └── skills/
│       └── brand-guidelines/   # Brand styling skill
│           └── SKILL.md
├── main.py                     # Research → Slides (JSON)
├── generate_pptx.py            # Slides (JSON) → PPTX file
├── sessions/                   # Output sessions
│   └── YYYYMMDD_HHMMSS_topic/
│       ├── research.md
│       ├── slides.json
│       ├── generate.js
│       └── presentation.pptx
└── README.md
```

## Usage

### Step 1: Research → Slides

Creates research and slide definitions in JSON format:

```bash
cd pptx-agent
python main.py "Your Topic Here"
```

**Output:**
- `sessions/YYYYMMDD_HHMMSS_topic/research.md` - Research findings
- `sessions/YYYYMMDD_HHMMSS_topic/slides.json` - Slide definitions

### Step 2: Slides → PowerPoint

Generates the PowerPoint file from slides.json:

```bash
# With specific session
python generate_pptx.py "20251021_071158_topic_name"

# Or use most recent session
python generate_pptx.py
```

**Output:**
- `generate.js` - Node.js generation script
- `presentation.pptx` - Final PowerPoint file

## Features

- **Orchestrator-Workers Pattern** - LLM-driven decision making
- **Brand Guidelines Skill** - Automatic styling with Navy Blue, Gold, Cream White
- **8 Slide Types** - title, bullets, charts (bar/pie/line), table, two_column, big_number
- **Cost Tracking** - Detailed breakdown after each run
- **Session Management** - Organized timestamped outputs

## Requirements

```bash
# Python dependencies
pip install claude-agent-sdk anyio rich

# Node.js for PPTX generation
npm install -g pptxgenjs
```

## Environment

Create `.env` file with:
```
ANTHROPIC_API_KEY=your_key_here
```
