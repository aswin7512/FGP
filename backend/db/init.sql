-- ============================================================================
-- Financial Goal Planner - Complete Database Initialization Script (init.sql)
-- Target: Supabase (PostgreSQL 15+)
-- ============================================================================

-- 1. EXTENSIONS
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 2. CUSTOM ENUM TYPES
DO $$ BEGIN
    CREATE TYPE risk_category AS ENUM (
        'Conservative',
        'Moderate',
        'Balanced',
        'Growth',
        'Aggressive'
    );
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE goal_category AS ENUM (
        'Retirement',
        'Education',
        'Vehicle',
        'Home',
        'Emergency Fund',
        'Custom'
    );
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE feasibility_status AS ENUM (
        'Feasible',
        'Stretch',
        'Unfeasible'
    );
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

-- ============================================================================
-- 3. TABLES (Data Store D1)
-- ============================================================================

-- 3.1 User Financial Profiles (Extends Supabase auth.users)
CREATE TABLE IF NOT EXISTS public.user_profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    age INTEGER CHECK (age >= 18 AND age <= 100),
    monthly_income NUMERIC(12, 2) DEFAULT 0.00 CHECK (monthly_income >= 0),
    monthly_expenses NUMERIC(12, 2) DEFAULT 0.00 CHECK (monthly_expenses >= 0),
    existing_savings NUMERIC(12, 2) DEFAULT 0.00 CHECK (existing_savings >= 0),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3.2 Risk Profiling & User Modelling (Module 3)
CREATE TABLE IF NOT EXISTS public.risk_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
    tolerance_score NUMERIC(5, 2) NOT NULL, -- Psychometric questionnaire score
    capacity_score NUMERIC(5, 2) NOT NULL,  -- Objective financial capacity score
    risk_class risk_category NOT NULL,
    questionnaire_responses JSONB DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT unique_user_risk_profile UNIQUE (user_id)
);

-- 3.3 Financial Goals & Feasibility (Module 1 & Module 4)
CREATE TABLE IF NOT EXISTS public.goals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.user_profiles(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    goal_type goal_category NOT NULL DEFAULT 'Custom',
    target_amount_today NUMERIC(14, 2) NOT NULL CHECK (target_amount_today > 0),
    inflation_rate NUMERIC(5, 2) DEFAULT 6.00 CHECK (inflation_rate >= 0),
    future_target_amount NUMERIC(14, 2) NOT NULL CHECK (future_target_amount > 0),
    target_date DATE NOT NULL,
    horizon_months INTEGER NOT NULL CHECK (horizon_months > 0),
    current_saved_amount NUMERIC(14, 2) DEFAULT 0.00 CHECK (current_saved_amount >= 0),
    required_monthly_sip NUMERIC(12, 2) NOT NULL CHECK (required_monthly_sip >= 0),
    expected_return_rate NUMERIC(5, 2) NOT NULL,
    feasibility feasibility_status NOT NULL,
    feasibility_notes TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3.4 AI Portfolio Allocations & Dynamic Glide-Path History (Module 2)
CREATE TABLE IF NOT EXISTS public.allocations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    goal_id UUID NOT NULL REFERENCES public.goals(id) ON DELETE CASCADE,
    equity_pct NUMERIC(5, 2) NOT NULL CHECK (equity_pct >= 0 AND equity_pct <= 100),
    mutual_fund_pct NUMERIC(5, 2) NOT NULL CHECK (mutual_fund_pct >= 0 AND mutual_fund_pct <= 100),
    debt_pct NUMERIC(5, 2) NOT NULL CHECK (debt_pct >= 0 AND debt_pct <= 100),
    expected_portfolio_return NUMERIC(5, 2),
    expected_volatility NUMERIC(5, 2),
    benchmark_60_40_return NUMERIC(5, 2),
    rebalance_reason TEXT DEFAULT 'Initial PPO Allocation',
    is_current BOOLEAN DEFAULT TRUE,
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT total_allocation_100 CHECK (equity_pct + mutual_fund_pct + debt_pct = 100.00)
);

-- 3.5 Goal SIP Contribution Logs (Dashboard Progress Tracking)
CREATE TABLE IF NOT EXISTS public.goal_contributions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    goal_id UUID NOT NULL REFERENCES public.goals(id) ON DELETE CASCADE,
    amount NUMERIC(12, 2) NOT NULL CHECK (amount > 0),
    contribution_date DATE DEFAULT CURRENT_DATE,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3.6 Market Data Cache (AMFI Mutual Fund NAV via MFapi.in)
CREATE TABLE IF NOT EXISTS public.market_nav_cache (
    scheme_code TEXT PRIMARY KEY,
    scheme_name TEXT NOT NULL,
    category TEXT, -- e.g., 'Equity', 'Debt', 'Hybrid'
    latest_nav NUMERIC(10, 4),
    annualized_return NUMERIC(6, 2),
    volatility NUMERIC(6, 2),
    last_fetched TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- 4. INDEXES FOR QUERY PERFORMANCE
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_goals_user_id ON public.goals(user_id);
CREATE INDEX IF NOT EXISTS idx_allocations_goal_id ON public.allocations(goal_id);
CREATE INDEX IF NOT EXISTS idx_contributions_goal_id ON public.goal_contributions(goal_id);

-- ============================================================================
-- 5. FUNCTIONS & TRIGGERS
-- ============================================================================

-- 5.1 Auto-refresh updated_at timestamps
CREATE OR REPLACE FUNCTION public.update_modified_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS update_user_profiles_modtime ON public.user_profiles;
CREATE TRIGGER update_user_profiles_modtime
    BEFORE UPDATE ON public.user_profiles
    FOR EACH ROW EXECUTE FUNCTION public.update_modified_column();

DROP TRIGGER IF EXISTS update_goals_modtime ON public.goals;
CREATE TRIGGER update_goals_modtime
    BEFORE UPDATE ON public.goals
    FOR EACH ROW EXECUTE FUNCTION public.update_modified_column();

-- 5.2 Auto-create user_profiles row upon Supabase Auth signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.user_profiles (id, full_name, email)
    VALUES (
        NEW.id,
        COALESCE(NEW.raw_user_meta_data->>'full_name', 'Investor'),
        NEW.email
    )
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- 5.3 Automatically update goal's current_saved_amount when a contribution is added
CREATE OR REPLACE FUNCTION public.sync_goal_saved_amount()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE public.goals
    SET current_saved_amount = (
        SELECT COALESCE(SUM(amount), 0)
        FROM public.goal_contributions
        WHERE goal_id = COALESCE(NEW.goal_id, OLD.goal_id)
    )
    WHERE id = COALESCE(NEW.goal_id, OLD.goal_id);
    RETURN NULL;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS trg_sync_goal_contributions ON public.goal_contributions;
CREATE TRIGGER trg_sync_goal_contributions
    AFTER INSERT OR UPDATE OR DELETE ON public.goal_contributions
    FOR EACH ROW EXECUTE FUNCTION public.sync_goal_saved_amount();

-- ============================================================================
-- 6. ROW LEVEL SECURITY (RLS)
-- ============================================================================
ALTER TABLE public.user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.risk_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.allocations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.goal_contributions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.market_nav_cache ENABLE ROW LEVEL SECURITY;

-- Drop existing policies if re-running script
DROP POLICY IF EXISTS "Users manage own profile" ON public.user_profiles;
DROP POLICY IF EXISTS "Users manage own risk profile" ON public.risk_profiles;
DROP POLICY IF EXISTS "Users manage own goals" ON public.goals;
DROP POLICY IF EXISTS "Users manage own goal allocations" ON public.allocations;
DROP POLICY IF EXISTS "Users manage own goal contributions" ON public.goal_contributions;
DROP POLICY IF EXISTS "Authenticated users read market cache" ON public.market_nav_cache;

-- Create Policies
CREATE POLICY "Users manage own profile" ON public.user_profiles
    FOR ALL USING (auth.uid() = id);

CREATE POLICY "Users manage own risk profile" ON public.risk_profiles
    FOR ALL USING (auth.uid() = user_id);

CREATE POLICY "Users manage own goals" ON public.goals
    FOR ALL USING (auth.uid() = user_id);

CREATE POLICY "Users manage own goal allocations" ON public.allocations
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM public.goals
            WHERE goals.id = allocations.goal_id AND goals.user_id = auth.uid()
        )
    );

CREATE POLICY "Users manage own goal contributions" ON public.goal_contributions
    FOR ALL USING (
        EXISTS (
            SELECT 1 FROM public.goals
            WHERE goals.id = goal_contributions.goal_id AND goals.user_id = auth.uid()
        )
    );

CREATE POLICY "Authenticated users read market cache" ON public.market_nav_cache
    FOR SELECT TO authenticated USING (true);

-- ============================================================================
-- 7. SEED INITIAL BENCHMARK MUTUAL FUND SCHEMES (AMFI Codes for MFapi.in)
-- ============================================================================
INSERT INTO public.market_nav_cache (scheme_code, scheme_name, category)
VALUES
    ('120716', 'UTI Nifty 50 Index Fund - Direct Plan - Growth', 'Equity'),
    ('118989', 'HDFC Mid-Cap Opportunities Fund - Direct Plan - Growth', 'Equity'),
    ('119062', 'HDFC Corporate Bond Fund - Direct Plan - Growth', 'Debt'),
    ('119551', 'SBI Liquid Fund - Direct Plan - Growth', 'Debt'),
    ('120503', 'ICICI Prudential Balanced Advantage Fund - Direct Plan - Growth', 'Hybrid')
ON CONFLICT (scheme_code) DO NOTHING;