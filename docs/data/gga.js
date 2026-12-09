window.GGA_DATA = {
  "updated": "2026-12-09 14:23 UTC",
  "competition": "generalist-gaming-agent",
  "deadline": "2027-03-01",
  "best": 0.018,
  "rank": 2050,
  "teams": 2163,
  "topPublic": 0.588,
  "slotsUsed": 4,
  "slotsTotal": 5,
  "scoredLimit": 2,
  "submissions": [
    {
      "id": "v2_greedy",
      "name": "v2 greedy",
      "short": "v2",
      "ref": "59585986",
      "official": false,
      "policy": "ε-greedy · frame-delta reward",
      "state": "scored",
      "score": 0.018,
      "history": [
        0.018
      ],
      "note": "Exploits the macro action that moved the screen most; explores one turn in five.",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-v2-greedy",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v2_greedy/agent.py"
    },
    {
      "id": "sample_baseline",
      "name": "sample baseline",
      "short": "sample",
      "ref": "59585614",
      "official": true,
      "policy": "Space · Enter · click · hold Right",
      "state": "scored",
      "score": 0.001,
      "history": [
        0.001
      ],
      "note": "The organisers' reference sample, verbatim. The floor and the correctness proof.",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-sample-baseline",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/sample_baseline/agent.py"
    }
  ],
  "queued": [
    {
      "id": "v3_nitrogen",
      "name": "v3 NitroGen-lite",
      "policy": "vision-action · k-NN over pixels",
      "note": "Pixels to actions, learned online from its own rollouts. Small-backbone version of the NitroGen recipe.",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v3_nitrogen/agent.py",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-v3-nitrogen"
    },
    {
      "id": "v4_vlm_rl",
      "name": "v4 Cradle-lite",
      "policy": "scene descriptor · tabular Q-learning",
      "note": "A visual descriptor stands in for the VLM caption; Q-learning over descriptor states is the RL loop.",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v4_vlm_rl/agent.py",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-v4-vlm-rl"
    },
    {
      "id": "v5_gamer",
      "name": "v5 Gamer-lite",
      "policy": "memory · reasoning · streaming Q(λ)",
      "note": "Short-term history, long-term memory, loop-breaking and eligibility traces on a tiny backbone.",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v5_gamer/agent.py",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-v5-gamer"
    }
  ],
  "held": [
    {
      "id": "v1_generalist",
      "name": "v1 generalist",
      "policy": "control inference + rotation",
      "note": "Keyboard/mouse profile from the brief, directions rotate, fire held in mouse games.",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v1_generalist/agent.py"
    }
  ],
  "games": [
    {
      "id": "asteroid_capitalist",
      "name": "Asteroid Capitalist",
      "genre": "Action",
      "tag": "lime",
      "metric": "dollars",
      "reference": 5760,
      "note": "Fly, aim with the mouse, hold fire. The sample never fires; the greedy agent learns the button changes the frame."
    },
    {
      "id": "blarglike",
      "name": "Blarglike",
      "genre": "Adventure",
      "tag": "cyan",
      "metric": "score",
      "reference": 902,
      "note": "Turn-based dungeon. Every press is one grid step and every step costs battery; a held key is a mistake here."
    },
    {
      "id": "cavebots",
      "name": "Cavebots",
      "genre": "Strategy",
      "tag": "violet",
      "metric": "survival seconds",
      "reference": 600,
      "note": "Dig, build, defend. Click-heavy, modal, and the hardest game for a control prior without a map."
    },
    {
      "id": "off_line",
      "name": "Off Line",
      "genre": "Racing",
      "tag": "amber",
      "metric": "score",
      "reference": 781,
      "note": "Stay on the green line. Space starts and restarts; arrows steer. Acceleration separates a run from a stall."
    }
  ],
  "info": [
    {
      "tag": "Metric",
      "value": "0–1",
      "title": "How it is scored",
      "text": "<code>(raw − floor) / (reference − floor)</code>, clamped. The idle agent sets the floor, so doing nothing earns zero. The mean over games is the leaderboard."
    },
    {
      "tag": "Budget",
      "value": "5 / day",
      "title": "The rule we keep",
      "text": "One approved submission at a time. Kernel-only, two scored, 540 minutes of runtime. The log records every spend."
    }
  ],
  "phases": [
    {
      "n": "01",
      "title": "Read the harness",
      "text": "Contract, timing grid, tool schemas, the real scoring code.",
      "state": "done"
    },
    {
      "n": "02",
      "title": "Keep the sample",
      "text": "Run the official agent verbatim. It is the floor and the correctness proof.",
      "state": "done"
    },
    {
      "n": "03",
      "title": "Add a prior",
      "text": "Control profile, rotation, fire, freeze recovery: v1.",
      "state": "done"
    },
    {
      "n": "04",
      "title": "Make it greedy",
      "text": "Frame change as immediate reward; ε-greedy over macros: v2.",
      "state": "now"
    },
    {
      "n": "05",
      "title": "Measure, then model",
      "text": "Score v2, find where the prior is blind, then spend the model budget there.",
      "state": "next"
    }
  ],
  "days": [
    {
      "date": "2026-12-09",
      "title": "Sample floor, then greedy",
      "points": [
        "Packaged the organisers' sample as a kernel and submitted it once (<b>59585614</b>).",
        "Pushed <b>v2 greedy</b>: frame delta as reward, ε-greedy over seven macros (<b>59585986</b>).",
        "Both runs sit in Kaggle's scoring queue; the CLI reports pending until the gateway rerun writes the score."
      ],
      "tags": [
        "baseline",
        "greedy",
        "pending"
      ]
    }
  ]
};
