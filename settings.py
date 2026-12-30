"""All settings in one place. Prices checked on 30 December 2026."""

MAIN_MODEL = "gpt-6-luna"
SECOND_MODEL = "claude-haiku-5-5"
ADVISOR_MODEL = "gpt-6.2-sol"  # only for agent 28, 20 times the price
EFFORT = "low"

BUDGET_USD = 10.00        # all paid calls together stop here
MAX_OUTPUT_TOKENS = 2000  # one answer, thinking included
TIMEOUT_SECONDS = 120

# US dollars per million tokens: input, output, cache read, cache write.
# A prompt longer than "limit" tokens pays the "long" prices for the whole call.
PRICES = {
    "gpt-6-luna": {
        "limit": 272_000,
        "short": (0.10, 0.50, 0.01, 0.125),
        "long": (0.20, 0.75, 0.02, 0.25),
    },
    "gpt-6.2-sol": {
        "limit": 272_000,
        "short": (2.00, 10.00, 0.20, 2.50),
        "long": (4.00, 15.00, 0.40, 5.00),
    },
    "claude-haiku-5-5": {
        "limit": 100_000,
        "short": (0.10, 0.50, 0.01, 0.125),
        "long": (0.50, 2.50, 0.05, 0.625),
    },
}
