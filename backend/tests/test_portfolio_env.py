
import numpy as np
from ml_engine.portfolio_env import PortfolioEnv


def test_environment_reset():

    env = PortfolioEnv()

    observation, info = env.reset()

    assert observation.shape == (13,)
    assert env.observation_space.contains(observation)
    assert info["balance"] == 100000

    env.close()


def test_environment_step():

    env = PortfolioEnv()

    observation, info = env.reset()

    action = env.action_space.sample()

    next_observation, reward, terminated, truncated, info = env.step(action)

    assert next_observation.shape == (13,)
    assert np.isfinite(reward)
    assert np.isfinite(info["balance"])

    env.close()


def test_allocation_weights():

    env = PortfolioEnv()

    action = np.array([1.0, 2.0, 3.0])

    weights = env._softmax(action)

    assert np.isclose(np.sum(weights), 1.0)
    assert np.all(weights >= 0)

    env.close()

