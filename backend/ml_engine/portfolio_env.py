
import gymnasium as gym
import numpy as np
from gymnasium import spaces


class PortfolioEnv(gym.Env):

    """
    Custom Gymnasium environment for the AI-Driven
    Financial Goal Planner.

    PPO learns how to allocate investments across:
    1. Equity
    2. Mutual Funds
    3. Debt

    The agent receives market information and generates
    portfolio allocation weights.
    """

    metadata = {"render_modes": ["human"]}

    def __init__(
        self,
        returns=None,
        risk_profile="medium",
        initial_balance=100000,
        window_size=20,
        lookahead_window=14,
        transaction_cost=0.0025,
        episode_length=None,
        seed=42
    ):

        super().__init__()

        # --------------------------------
        # 1. Environment Configuration
        # --------------------------------

        self.asset_names = [
            "Equity",
            "Mutual Funds",
            "Debt"
        ]

        self.n_assets = len(self.asset_names)

        self.window_size = window_size
        self.lookahead_window = lookahead_window

        self.initial_balance = initial_balance
        self.transaction_cost = transaction_cost

        self.risk_profiles = {
            "low": [1, 0, 0],
            "medium": [0, 1, 0],
            "high": [0, 0, 1]
        }

        if risk_profile not in self.risk_profiles:
            raise ValueError(
                "Risk profile must be low, medium, or high."
            )

        self.risk_profile = risk_profile

        self.risk_encoding = np.array(
            self.risk_profiles[risk_profile],
            dtype=np.float32
        )

        # --------------------------------
        # 2. Market Returns
        # --------------------------------

        if returns is None:

            # Synthetic data for testing only.
            # Replace with historical Indian market
            # returns before actual model training.

            rng = np.random.default_rng(seed)

            mean_returns = np.array([
                0.0006,
                0.0004,
                0.0002
            ])

            volatility = np.array([
                0.018,
                0.012,
                0.004
            ])

            returns = rng.normal(
                loc=mean_returns,
                scale=volatility,
                size=(1000, self.n_assets)
            )

        self.returns = np.asarray(
            returns,
            dtype=np.float32
        )

        if self.returns.ndim != 2:
            raise ValueError(
                "Returns must be a 2D array."
            )

        if self.returns.shape[1] != self.n_assets:
            raise ValueError(
                "Returns must contain exactly 3 asset columns."
            )

        if not np.all(np.isfinite(self.returns)):
            raise ValueError(
                "Returns contain invalid numerical values."
            )

        if len(self.returns) <= self.window_size:
            raise ValueError(
                "Not enough return data for the selected window size."
            )

        if self.lookahead_window < 2:
            raise ValueError(
                "Lookahead window must be at least 2."
            )

        self.episode_length = episode_length

        if (
            self.episode_length is not None
            and self.episode_length < 1
        ):
            raise ValueError(
                "Episode length must be positive."
            )

        self.n_periods = len(self.returns)

        # --------------------------------
        # 3. Action Space
        # --------------------------------

        # PPO produces three allocation logits.
        # Softmax converts them into portfolio weights.

        self.action_space = spaces.Box(
            low=-5.0,
            high=5.0,
            shape=(self.n_assets,),
            dtype=np.float32
        )

        # --------------------------------
        # 4. Observation Space
        # --------------------------------

        # Observation consists of:
        # 3 normalized returns
        # 3 rolling volatilities
        # 3 current portfolio weights
        # 1 remaining horizon ratio
        # 3 risk profile encoding

        self.observation_size = (
            self.n_assets * 3 + 1 + 3
        )

        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(self.observation_size,),
            dtype=np.float32
        )

        # --------------------------------
        # 5. Initial Portfolio State
        # --------------------------------

        self.current_weights = np.array(
            [1 / 3, 1 / 3, 1 / 3],
            dtype=np.float32
        )

        self.balance = initial_balance

        self.current_step = self.window_size

        self.start_step = self.window_size

        self.end_step = self.n_periods

        self.steps_taken = 0

        # --------------------------------
        # 6. Oracle Allocation Candidates
        # --------------------------------

        self.oracle_weights = self._generate_oracle_weights()

    # ================================================
    # SOFTMAX
    # ================================================

    def _softmax(self, action):

        action = np.asarray(
            action,
            dtype=np.float32
        )

        action = action - np.max(action)

        exp_values = np.exp(action)

        weights = exp_values / np.sum(exp_values)

        return weights.astype(np.float32)

    # ================================================
    # GENERATE ORACLE WEIGHTS
    # ================================================

    def _generate_oracle_weights(self):

        candidates = []

        # Generate long-only allocations in 10% increments.

        for equity in range(11):

            for mutual_funds in range(11 - equity):

                debt = 10 - equity - mutual_funds

                weights = np.array([
                    equity / 10,
                    mutual_funds / 10,
                    debt / 10
                ])

                candidates.append(weights)

        return np.array(candidates, dtype=np.float32)

    # ================================================
    # CALCULATE SHARPE RATIO
    # ================================================

    def _calculate_sharpe(self, portfolio_returns):

        if len(portfolio_returns) < 2:
            return 0.0

        mean_return = np.mean(portfolio_returns)

        std_return = np.std(
            portfolio_returns,
            ddof=1
        )

        if std_return < 1e-8:
            return 0.0

        sharpe_ratio = (
            mean_return / std_return
        ) * np.sqrt(252)

        return float(sharpe_ratio)

    # ================================================
    # CALCULATE ORACLE SHARPE
    # ================================================

    def _calculate_oracle_sharpe(self, future_returns):

        portfolio_returns = (
            future_returns @ self.oracle_weights.T
        )

        mean_returns = np.mean(
            portfolio_returns,
            axis=0
        )

        std_returns = np.std(
            portfolio_returns,
            axis=0,
            ddof=1
        )

        sharpe_ratios = np.divide(
            mean_returns * np.sqrt(252),
            std_returns,
            out=np.zeros_like(mean_returns),
            where=std_returns > 1e-8
        )

        return float(np.max(sharpe_ratios))

    # ================================================
    # BUILD OBSERVATION
    # ================================================

    def _get_observation(self):

        start = self.current_step - self.window_size

        end = self.current_step

        historical_returns = self.returns[start:end]

        # Average normalized returns.

        normalized_returns = (
            np.mean(historical_returns, axis=0) / 0.05
        )

        # Rolling volatility.

        rolling_volatility = np.std(
            historical_returns,
            axis=0
        ) / 0.05

        # Remaining investment horizon.

        remaining_horizon = max(
            0.0,
            (self.end_step - self.current_step)
            / max(1, self.end_step - self.start_step)
        )

        observation = np.concatenate([
            normalized_returns,
            rolling_volatility,
            self.current_weights,
            np.array([remaining_horizon]),
            self.risk_encoding
        ])

        return observation.astype(np.float32)

    # ================================================
    # RESET ENVIRONMENT
    # ================================================

    def reset(self, seed=None, options=None):

        super().reset(seed=seed)

        self.current_weights = np.array(
            [1 / 3, 1 / 3, 1 / 3],
            dtype=np.float32
        )

        self.balance = self.initial_balance

        self.current_step = self.window_size

        self.start_step = self.window_size

        if self.episode_length is None:

            self.end_step = self.n_periods

        else:

            self.end_step = min(
                self.start_step + self.episode_length,
                self.n_periods
            )

        self.steps_taken = 0

        observation = self._get_observation()

        info = {
            "balance": self.balance,
            "portfolio_weights": self.current_weights.copy()
        }

        return observation, info

    # ================================================
    # STEP ENVIRONMENT
    # ================================================

    def step(self, action):

        # Convert PPO action into allocation weights.

        new_weights = self._softmax(action)

        # Calculate portfolio turnover.

        turnover = np.sum(
            np.abs(new_weights - self.current_weights)
        )

        # Transaction cost.

        cost = (
            turnover
            * self.transaction_cost
        )

        # Get future market returns for reward calculation.

        future_end = min(
            self.current_step + self.lookahead_window,
            self.end_step
        )

        future_returns = self.returns[
            self.current_step:future_end
        ]

        # Calculate agent's portfolio performance.

        agent_returns = (
            future_returns @ new_weights
        )

        agent_sharpe = self._calculate_sharpe(
            agent_returns
        )

        # Calculate future oracle performance.

        oracle_sharpe = self._calculate_oracle_sharpe(
            future_returns
        )

        # Negative Sharpe regret.

        regret = oracle_sharpe - agent_sharpe

        reward = -regret - (cost * 100)

        # Realized next-period portfolio return.

        realized_return = float(
            self.returns[self.current_step] @ new_weights
        )

        # Update portfolio balance.

        self.balance *= (
            1 + realized_return - cost
        )

        # Update allocation weights.

        self.current_weights = new_weights.copy()

        # Advance environment.

        self.current_step += 1

        self.steps_taken += 1

        terminated = (
            self.current_step >= self.end_step
        )

        truncated = False

        observation = self._get_observation()

        info = {
            "portfolio_weights": self.current_weights.copy(),
            "balance": self.balance,
            "portfolio_return": realized_return,
            "transaction_cost": cost,
            "agent_sharpe": agent_sharpe,
            "oracle_sharpe": oracle_sharpe,
            "sharpe_regret": regret
        }

        return (
            observation,
            float(reward),
            terminated,
            truncated,
            info
        )

    # ================================================
    # RENDER ENVIRONMENT
    # ================================================

    def render(self):

        print("\n----- Portfolio Status -----")

        print(f"Balance: ₹{self.balance:.2f}")

        for name, weight in zip(
            self.asset_names,
            self.current_weights
        ):

            print(
                f"{name}: {weight * 100:.2f}%"
            )

        print("----------------------------\n")

    # ================================================
    # CLOSE ENVIRONMENT
    # ================================================

    def close(self):

        pass
