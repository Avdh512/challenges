window.GGA_DATA = {
  "updated": "2026-12-13 08:08 UTC",
  "competition": "generalist-gaming-agent",
  "deadline": "2027-03-01",
  "best": 0.023,
  "rank": 2380,
  "teams": 2528,
  "topPublic": 0.588,
  "slotsUsed": 0,
  "slotsTotal": 5,
  "scoredLimit": 2,
  "submissions": [
    {
      "id": "v6_perceiver",
      "name": "v6 Perceiver",
      "short": "v6",
      "ref": "59644296",
      "official": false,
      "policy": "blobs · aimed fire · scroll-verified steering",
      "state": "scored",
      "score": 0.003,
      "history": [
        0.003
      ],
      "note": "The first agent that looks at the screen: connected-component sprites, pointer on the target, evidence-based direction changes.",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-v6-perceiver",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v6_perceiver/agent.py"
    },
    {
      "id": "v5_gamer",
      "name": "v5 Gamer-lite",
      "short": "v5",
      "ref": "59622142",
      "official": false,
      "policy": "memory · reasoning · streaming Q(λ)",
      "state": "scored",
      "score": 0.023,
      "history": [
        0.023
      ],
      "note": "Short-term history, long-term memory, loop-breaking and eligibility traces on a tiny backbone. Gamer's recipe, shrunk to tabular Q(λ).",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-v5-gamer",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v5_gamer/agent.py"
    },
    {
      "id": "v4_vlm_rl",
      "name": "v4 Cradle-lite",
      "short": "v4",
      "ref": "59602680",
      "official": false,
      "policy": "scene descriptor · tabular Q-learning",
      "state": "scored",
      "score": 0.019,
      "history": [
        0.019
      ],
      "note": "A 12-bit luma descriptor stands in for the VLM caption; Q-learning over those states is the RL loop.",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-v4-vlm-rl",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v4_vlm_rl/agent.py"
    },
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
      "id": "v3_nitrogen",
      "name": "v3 NitroGen-lite",
      "short": "v3",
      "ref": "59601858",
      "official": false,
      "policy": "vision-action · k-NN over pixels",
      "state": "scored",
      "score": 0.014,
      "history": [
        0.014
      ],
      "note": "Pixels to actions, learned online from its own rollouts. NitroGen's loop on a 247-byte feature and a k-NN head.",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-v3-nitrogen",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v3_nitrogen/agent.py"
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
  "queued": [],
  "held": [
    {
      "id": "v1_generalist",
      "name": "v1 generalist",
      "policy": "control inference + rotation",
      "note": "Keyboard/mouse profile from the brief, directions rotate, fire held in mouse games.",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v1_generalist/agent.py"
    },
    {
      "id": "v7_drex",
      "name": "v7 Drex",
      "policy": "organisers' 255-way decision model + edited inference",
      "note": "The Drex Max starter, edited: 0.2 s pacing, turn-mode taps, start step, static recovery, no-idle bias, mouse fire. Attaches the public nace-ai/drex-max model; built, not submitted.",
      "code": "https://github.com/Avdh512/challenges/blob/main/challenge_2/agents/v7_drex/agent.py",
      "kaggle": "https://www.kaggle.com/code/demonislive/gga-v7-drex"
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
      "text": "Official agent verbatim. Scored <b>0.001</b>: the floor, exactly as expected.",
      "state": "done"
    },
    {
      "n": "03",
      "title": "Add a prior",
      "text": "Control profile, rotation, fire, freeze recovery: v1. Held for comparison.",
      "state": "done"
    },
    {
      "n": "04",
      "title": "Make it greedy",
      "text": "Frame change as reward; ε-greedy over macros: v2, scored <b>0.018</b>.",
      "state": "done"
    },
    {
      "n": "05",
      "title": "Borrow three recipes",
      "text": "v3 pixels→actions <b>0.014</b>, v4 descriptor+RL <b>0.019</b>, v5 memory+Q(λ) <b>0.023</b>.",
      "state": "done"
    },
    {
      "n": "06",
      "title": "Measure perception",
      "text": "v6 classical CV scored <b>0.003</b>: a regression. Sprites without a task model are not perception; the negative result retired the naive detector.",
      "state": "done"
    },
    {
      "n": "07",
      "title": "Use the provided model",
      "text": "v7 adapts the organisers' Drex Max decision model and edits the inference policy. Built and kernel-checked; not submitted without approval.",
      "state": "now"
    }
  ],
  "days": [
    {
      "date": "2026-12-09",
      "title": "Sample floor, then four agents",
      "points": [
        "Packaged the organisers' sample as a kernel and submitted it once (<b>59585614</b>).",
        "Pushed <b>v2 greedy</b>: frame delta as reward, ε-greedy over seven macros (<b>59585986</b>).",
        "Kaggle caps a team at two pending submissions; an Actions watcher fed the last three in as slots freed (<b>59601858</b>, <b>59602680</b>, <b>59622142</b>)."
      ],
      "tags": [
        "baseline",
        "greedy",
        "vision-action",
        "RL",
        "memory"
      ]
    },
    {
      "date": "2026-12-10",
      "title": "All five settled",
      "points": [
        "Sample <b>0.001</b> · v3 NitroGen-lite <b>0.014</b> · v2 greedy <b>0.018</b> · v4 Cradle-lite <b>0.019</b> · v5 Gamer-lite <b>0.023</b>.",
        "Best public <b>0.023</b>, rank <b>2,096</b> of 2,239 teams. Leader <b>0.588</b>; a public-only notebook reports <b>0.196</b>.",
        "The negative result is the useful one: frame change is not reward, and a 12-bit descriptor is not perception. Every variant sits inside one 0.009 band."
      ],
      "tags": [
        "results",
        "negative-result",
        "next: perception"
      ]
    },
    {
      "date": "2026-12-13",
      "title": "v6 measured, v7 built",
      "points": [
        "v6 Perceiver settled at <b>0.003</b>: the first perception pass lost ground, and the negative result is recorded.",
        "Built <b>v7 Drex</b> from the organisers' starter: 255-option table untouched, seven inference edits (0.2 s pacing, turn mode, start step, static recovery, no-idle, mouse fire, fallback).",
        "Local contract, Drex and latency checks pass; the kernel is pushed. No submission without explicit approval."
      ],
      "tags": [
        "negative-result",
        "drex",
        "weights",
        "built"
      ]
    }
  ]
};
