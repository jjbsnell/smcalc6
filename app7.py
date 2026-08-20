import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

# ============================================================
# SINGLE PARENT FINANCIAL MODEL
# 2026/27 — GREATER LONDON
#
# POST-BIRTH MODEL ONLY
#
# Notes:
# - No pregnancy / pre-birth scenario.
# - No claimant-age selector.
# - No child-age selector.
# - Child Benefit and UC child element are modelled post-birth.
# - "Other genuinely UC-disregarded cash" is added to household
#   disposable income but is NOT treated as taxable earnings.
# - The graph contains:
#       1. Fixed comparison lines with £0 other cash
#       2. A selected-scenario line using the selected other cash
# ============================================================

st.set_page_config(
    page_title="Single Parent Financial Model",
    page_icon="£",
    layout="wide",
)

# ============================================================
# 1. 2026/27 RATES
# ============================================================

PERSONAL_ALLOWANCE = 12_570
BASIC_RATE_BAND = 37_700
ADDITIONAL_RATE_THRESHOLD = 125_140

BASIC_RATE = 0.20
HIGHER_RATE = 0.40
ADDITIONAL_RATE = 0.45

EMPLOYEE_NI_PRIMARY_THRESHOLD = 12_570
EMPLOYEE_NI_UPPER_LIMIT = 50_270
EMPLOYEE_NI_MAIN_RATE = 0.08
EMPLOYEE_NI_UPPER_RATE = 0.02

SE_CLASS4_LOWER_LIMIT = 12_570
SE_CLASS4_UPPER_LIMIT = 50_270
SE_CLASS4_MAIN_RATE = 0.06
SE_CLASS4_UPPER_RATE = 0.02

# Universal Credit
UC_STANDARD_ALLOWANCE_25_PLUS = 424.90
UC_CHILD_ELEMENT = 303.94
UC_TAPER = 0.55

UC_WORK_ALLOWANCE_HOUSING = 427.00
UC_WORK_ALLOWANCE_NO_HOUSING = 710.00

UC_CAPITAL_DISREGARD = 6_000
UC_CAPITAL_LIMIT = 16_000
UC_TARIFF_RATE = 4.35

# Benefit cap — Greater London
BENEFIT_CAP_GREATER_LONDON = 2_110.25
BENEFIT_CAP_EARNINGS_THRESHOLD = 881.00

# Child Benefit
CHILD_BENEFIT_WEEKLY = 27.05
CHILD_BENEFIT_ANNUAL = CHILD_BENEFIT_WEEKLY * 52
CHILD_BENEFIT_MONTHLY = CHILD_BENEFIT_ANNUAL / 12

CHILD_BENEFIT_HIC_START = 60_000
CHILD_BENEFIT_HIC_FULL = 80_000

# Central London LHA scenario rates
LHA_1_BED_WEEKLY = 331.39
LHA_2_BED_WEEKLY = 412.86

LHA_1_BED = LHA_1_BED_WEEKLY * 52 / 12
LHA_2_BED = LHA_2_BED_WEEKLY * 52 / 12

# CMS
MINIMUM_SUPPORT = 400.00

# MIF
NATIONAL_LIVING_WAGE = 12.71
MIF_HOURS_3_TO_12 = 30
MIF_HOURS_13_PLUS = 35


# ============================================================
# 2. DISPLAY HELPERS
# ============================================================

def money(value):
    return f"£{value:,.0f}"


def money2(value):
    return f"£{value:,.2f}"


# ============================================================
# 3. TAX
# ============================================================

def calculate_income_tax(gross):
    gross = max(0.0, float(gross))

    if gross <= 100_000:
        allowance = PERSONAL_ALLOWANCE
    else:
        allowance_reduction = (gross - 100_000) / 2
        allowance = max(
            0.0,
            PERSONAL_ALLOWANCE - allowance_reduction,
        )

    taxable = max(0.0, gross - allowance)

    basic_taxable = min(
        taxable,
        BASIC_RATE_BAND,
    )

    basic_tax = basic_taxable * BASIC_RATE

    higher_taxable = max(
        0.0,
        min(
            taxable,
            ADDITIONAL_RATE_THRESHOLD - allowance,
        ) - BASIC_RATE_BAND,
    )

    higher_tax = higher_taxable * HIGHER_RATE

    additional_taxable = max(
        0.0,
        taxable
        - max(
            0.0,
            ADDITIONAL_RATE_THRESHOLD - allowance,
        ),
    )

    additional_tax = additional_taxable * ADDITIONAL_RATE

    return {
        "allowance": allowance,
        "taxable": taxable,
        "basic_tax": basic_tax,
        "higher_tax": higher_tax,
        "additional_tax": additional_tax,
        "total": (
            basic_tax
            + higher_tax
            + additional_tax
        ),
    }


# ============================================================
# 4. EMPLOYEE NI
# ============================================================

def calculate_employee_ni(gross):
    gross = max(0.0, float(gross))

    main_band = min(
        max(
            0.0,
            gross - EMPLOYEE_NI_PRIMARY_THRESHOLD,
        ),
        EMPLOYEE_NI_UPPER_LIMIT
        - EMPLOYEE_NI_PRIMARY_THRESHOLD,
    )

    upper_band = max(
        0.0,
        gross - EMPLOYEE_NI_UPPER_LIMIT,
    )

    main_ni = main_band * EMPLOYEE_NI_MAIN_RATE
    upper_ni = upper_band * EMPLOYEE_NI_UPPER_RATE

    return {
        "main": main_ni,
        "upper": upper_ni,
        "total": main_ni + upper_ni,
    }


# ============================================================
# 5. SELF-EMPLOYED CLASS 4 NI
# ============================================================

def calculate_self_employed_ni(profit):
    profit = max(0.0, float(profit))

    main_band = min(
        max(
            0.0,
            profit - SE_CLASS4_LOWER_LIMIT,
        ),
        SE_CLASS4_UPPER_LIMIT
        - SE_CLASS4_LOWER_LIMIT,
    )

    upper_band = max(
        0.0,
        profit - SE_CLASS4_UPPER_LIMIT,
    )

    main_ni = main_band * SE_CLASS4_MAIN_RATE
    upper_ni = upper_band * SE_CLASS4_UPPER_RATE

    return {
        "main": main_ni,
        "upper": upper_ni,
        "total": main_ni + upper_ni,
    }


# ============================================================
# 6. EMPLOYED INCOME
# ============================================================

def calculate_employed_income(monthly_gross):
    annual_gross = max(
        0.0,
        monthly_gross * 12,
    )

    tax = calculate_income_tax(annual_gross)
    ni = calculate_employee_ni(annual_gross)

    annual_net = (
        annual_gross
        - tax["total"]
        - ni["total"]
    )

    return {
        "annual_gross": annual_gross,
        "annual_tax": tax["total"],
        "annual_ni": ni["total"],
        "monthly_tax": tax["total"] / 12,
        "monthly_ni": ni["total"] / 12,
        "monthly_net": annual_net / 12,
        "tax": tax,
        "ni": ni,
    }


# ============================================================
# 7. SELF-EMPLOYED INCOME
# ============================================================

def calculate_self_employed_income(
    monthly_turnover,
    monthly_expenses,
):
    annual_turnover = max(
        0.0,
        monthly_turnover * 12,
    )

    annual_expenses = max(
        0.0,
        monthly_expenses * 12,
    )

    annual_profit = max(
        0.0,
        annual_turnover - annual_expenses,
    )

    tax = calculate_income_tax(annual_profit)
    ni = calculate_self_employed_ni(annual_profit)

    annual_net = (
        annual_profit
        - tax["total"]
        - ni["total"]
    )

    return {
        "annual_turnover": annual_turnover,
        "annual_expenses": annual_expenses,
        "annual_profit": annual_profit,
        "annual_tax": tax["total"],
        "annual_ni": ni["total"],
        "monthly_profit": annual_profit / 12,
        "monthly_tax": tax["total"] / 12,
        "monthly_ni": ni["total"] / 12,
        "monthly_net": annual_net / 12,
        "tax": tax,
        "ni": ni,
    }


# ============================================================
# 8. MIF
#
# IMPORTANT:
#
# The model does NOT ask for the child's age.
#
# For information:
# - lead carer with youngest child under 1:
#       no work-related requirements
# - youngest child aged 1:
#       work-focused interview only
# - youngest child aged 2:
#       work preparation
# - youngest child aged 3–12:
#       all work-related requirements;
#       expected hours generally 30/week
# - youngest child aged 13+:
#       all work-related requirements;
#       expected hours generally 35/week
#
# Therefore MIF can become relevant for a self-employed
# claimant once the youngest child reaches the relevant
# age and the claimant is subject to all work-related
# requirements.
#
# This model deliberately does NOT use child age as an
# input, so the core financial scenario remains post-birth
# without an age selector.
# ============================================================

def calculate_mif(hours_per_week):
    gross_annual = (
        NATIONAL_LIVING_WAGE
        * hours_per_week
        * 52
    )

    gross_monthly = gross_annual / 12

    tax = calculate_income_tax(gross_annual)
    ni = calculate_employee_ni(gross_annual)

    net_annual = (
        gross_annual
        - tax["total"]
        - ni["total"]
    )

    return {
        "hours_per_week": hours_per_week,
        "gross_annual": gross_annual,
        "gross_monthly": gross_monthly,
        "net_annual": net_annual,
        "net_monthly": net_annual / 12,
    }


# ============================================================
# 9. CHILD BENEFIT
# ============================================================

def calculate_child_benefit(adjusted_net_income):
    if adjusted_net_income <= CHILD_BENEFIT_HIC_START:
        charge = 0.0

    elif adjusted_net_income >= CHILD_BENEFIT_HIC_FULL:
        charge = CHILD_BENEFIT_ANNUAL

    else:
        excess = (
            adjusted_net_income
            - CHILD_BENEFIT_HIC_START
        )

        charge = (
            CHILD_BENEFIT_ANNUAL
            * excess
            / 20_000
        )

    net_annual = (
        CHILD_BENEFIT_ANNUAL
        - charge
    )

    return {
        "gross_annual": CHILD_BENEFIT_ANNUAL,
        "charge": charge,
        "net_annual": net_annual,
        "net_monthly": net_annual / 12,
    }


# ============================================================
# 10. CMS
# ============================================================

def calculate_cms(
    father_gross_annual,
    shared_care_nights=0,
):
    weekly_income = min(
        max(0.0, father_gross_annual) / 52,
        3_000,
    )

    if weekly_income < 7:
        weekly_cms = 0.0
        rate = "Nil rate"

    elif weekly_income <= 100:
        weekly_cms = 7.0
        rate = "Flat rate"

    elif weekly_income < 200:
        weekly_cms = (
            7.0
            + 0.17 * (weekly_income - 100)
        )
        rate = "Reduced rate"

    elif weekly_income <= 800:
        weekly_cms = weekly_income * 0.12
        rate = "Basic rate"

    else:
        weekly_cms = (
            800 * 0.12
            + (weekly_income - 800) * 0.09
        )
        rate = "Basic Plus"

    # Flat rate + 52 nights or more = nil liability
    if rate == "Flat rate":
        if shared_care_nights >= 52:
            weekly_cms = 0.0

    else:
        if 52 <= shared_care_nights <= 103:
            weekly_cms *= 6 / 7

        elif 104 <= shared_care_nights <= 155:
            weekly_cms *= 5 / 7

        elif 156 <= shared_care_nights <= 174:
            weekly_cms *= 4 / 7

        elif shared_care_nights >= 175:
            weekly_cms = max(
                0.0,
                weekly_cms * 0.5 - 7,
            )

    monthly_cms = (
        weekly_cms * 52 / 12
    )

    support = max(
        MINIMUM_SUPPORT,
        monthly_cms,
    )

    return {
        "weekly_income": weekly_income,
        "weekly_cms": weekly_cms,
        "monthly_cms": monthly_cms,
        "support": support,
        "rate": rate,
    }


# ============================================================
# 11. LHA
# ============================================================

def get_lha(bedrooms):
    if bedrooms == 1:
        return LHA_1_BED

    return LHA_2_BED


# ============================================================
# 12. UC CAPITAL
# ============================================================

def calculate_capital_tariff(savings):
    savings = max(
        0.0,
        float(savings),
    )

    if savings <= UC_CAPITAL_DISREGARD:
        return 0.0

    if savings > UC_CAPITAL_LIMIT:
        return None

    excess = (
        savings
        - UC_CAPITAL_DISREGARD
    )

    units = np.ceil(
        excess / 250
    )

    return units * UC_TARIFF_RATE


# ============================================================
# 13. UNIVERSAL CREDIT
# ============================================================

def calculate_uc(
    net_earnings,
    rent,
    bedrooms,
    savings,
    apply_mif=False,
    mif_net_monthly=0.0,
):
    capital_tariff = calculate_capital_tariff(
        savings
    )

    if capital_tariff is None:
        return {
            "eligible": False,
            "maximum_uc": 0.0,
            "housing_element": 0.0,
            "work_allowance": 0.0,
            "earnings_used": net_earnings,
            "earnings_deduction": 0.0,
            "capital_tariff": 0.0,
            "uc_before_cap": 0.0,
            "mif": 0.0,
        }

    lha = get_lha(bedrooms)

    housing_element = min(
        max(0.0, rent),
        lha,
    )

    # Post-birth: claimant + one child
    maximum_uc = (
        UC_STANDARD_ALLOWANCE_25_PLUS
        + UC_CHILD_ELEMENT
        + housing_element
    )

    if apply_mif:
        earnings_used = max(
            net_earnings,
            mif_net_monthly,
        )
    else:
        earnings_used = net_earnings

    work_allowance = (
        UC_WORK_ALLOWANCE_HOUSING
        if housing_element > 0
        else UC_WORK_ALLOWANCE_NO_HOUSING
    )

    earnings_above_allowance = max(
        0.0,
        earnings_used - work_allowance,
    )

    earnings_deduction = (
        earnings_above_allowance
        * UC_TAPER
    )

    uc_before_cap = max(
        0.0,
        maximum_uc
        - earnings_deduction
        - capital_tariff,
    )

    return {
        "eligible": True,
        "maximum_uc": maximum_uc,
        "housing_element": housing_element,
        "work_allowance": work_allowance,
        "earnings_used": earnings_used,
        "earnings_deduction": earnings_deduction,
        "capital_tariff": capital_tariff,
        "uc_before_cap": uc_before_cap,
        "mif": (
            mif_net_monthly
            if apply_mif
            else 0.0
        ),
    }


# ============================================================
# 14. HOUSEHOLD CALCULATION
# ============================================================

def calculate_household(
    mother_income,
    employment_type,
    business_expenses,
    startup_period,
    gainfully_self_employed,
    rent,
    bedrooms,
    savings,
    other_disregarded_cash,
    father_income,
    shared_care_nights,
    council_tax,
    utilities,
    food,
    baby_costs,
    transport,
    mif_applies=False,
    mif_hours=30,
):
    # --------------------------------------------------------
    # Mother's work income
    # --------------------------------------------------------

    if employment_type == "employed":

        work = calculate_employed_income(
            mother_income
        )

        net_work_income = work[
            "monthly_net"
        ]

        uc_earnings = net_work_income

        mif = None

        actual_mif_applies = False

    else:

        work = calculate_self_employed_income(
            mother_income,
            business_expenses,
        )

        net_work_income = work[
            "monthly_net"
        ]

        uc_earnings = net_work_income

        mif = calculate_mif(
            mif_hours
        )

        # MIF only applies when:
        # - self-employed
        # - gainfully self-employed
        # - not in start-up period
        # - user has explicitly selected that the
        #   MIF should apply
        actual_mif_applies = (
            gainfully_self_employed
            and not startup_period
            and mif_applies
        )

    mif_amount = (
        mif["net_monthly"]
        if actual_mif_applies
        else 0.0
    )

    # --------------------------------------------------------
    # CMS
    # --------------------------------------------------------

    cms = calculate_cms(
        father_gross_annual=father_income,
        shared_care_nights=shared_care_nights,
    )

    support = cms["support"]

    # --------------------------------------------------------
    # UC
    # --------------------------------------------------------

    uc = calculate_uc(
        net_earnings=uc_earnings,
        rent=rent,
        bedrooms=bedrooms,
        savings=savings,
        apply_mif=actual_mif_applies,
        mif_net_monthly=mif_amount,
    )

    # --------------------------------------------------------
    # Child Benefit
    # --------------------------------------------------------

    if employment_type == "employed":
        adjusted_net_income = work[
            "annual_gross"
        ]
    else:
        adjusted_net_income = work[
            "annual_profit"
        ]

    child_benefit = calculate_child_benefit(
        adjusted_net_income
    )

    child_benefit_monthly = (
        child_benefit["net_monthly"]
    )

    # --------------------------------------------------------
    # Benefit Cap
    # --------------------------------------------------------

    cap_test_earnings = net_work_income

    cap_exempt = (
        cap_test_earnings
        >= BENEFIT_CAP_EARNINGS_THRESHOLD
    )

    benefit_cap_applies = not cap_exempt

    benefits_before_cap = (
        uc["uc_before_cap"]
        + child_benefit_monthly
    )

    if benefit_cap_applies:

        benefit_cap_reduction = max(
            0.0,
            benefits_before_cap
            - BENEFIT_CAP_GREATER_LONDON,
        )

    else:

        benefit_cap_reduction = 0.0

    actual_uc = max(
        0.0,
        uc["uc_before_cap"]
        - benefit_cap_reduction,
    )

    total_benefits = (
        actual_uc
        + child_benefit_monthly
    )

    # --------------------------------------------------------
    # IMPORTANT:
    #
    # Other genuinely UC-disregarded cash:
    #
    # - IS added to household income
    # - IS NOT taxed
    # - IS NOT included in mother's employment/self-employment
    #   income
    # - DOES NOT alter the UC earnings calculation
    # --------------------------------------------------------

    total_income = (
        net_work_income
        + total_benefits
        + support
        + other_disregarded_cash
    )

    # --------------------------------------------------------
    # Costs
    # --------------------------------------------------------

    lha = get_lha(bedrooms)

    rent_above_lha = max(
        0.0,
        rent - lha,
    )

    household_costs = (
        council_tax
        + utilities
        + food
        + baby_costs
        + transport
    )

    total_outgoings = (
        rent
        + household_costs
    )

    disposable = (
        total_income
        - total_outgoings
    )

    return {
        "work": work,
        "net_work_income": net_work_income,
        "uc_earnings": uc_earnings,
        "mif": mif,
        "mif_applies": actual_mif_applies,
        "cms": cms,
        "support": support,
        "uc": uc,
        "child_benefit": child_benefit,
        "child_benefit_monthly": child_benefit_monthly,
        "total_benefits": total_benefits,
        "cap_test_earnings": cap_test_earnings,
        "cap_exempt": cap_exempt,
        "benefit_cap_applies": benefit_cap_applies,
        "benefits_before_cap": benefits_before_cap,
        "benefit_cap_reduction": benefit_cap_reduction,
        "actual_uc": actual_uc,
        "lha": lha,
        "rent_above_lha": rent_above_lha,
        "household_costs": household_costs,
        "total_outgoings": total_outgoings,
        "total_income": total_income,
        "other_disregarded_cash": other_disregarded_cash,
        "disposable": disposable,
    }


# ============================================================
# 15. UI — SIDEBAR
# ============================================================

st.title(
    "Single Parent Financial Model"
)

st.caption(
    "2026/27 Greater London — post-birth scenario"
)

st.info(
    "This is a planning model, not an official DWP, HMRC "
    "or Child Maintenance Service calculation."
)

with st.sidebar:

    st.header("Scenario")

    bedrooms = st.radio(
        "Property size being modelled",
        [1, 2],
        index=1,
        format_func=lambda x: (
            f"{x} bedroom"
            if x == 1
            else f"{x} bedrooms"
        ),
    )

    employment_type = st.radio(
        "Work status",
        [
            "Employed",
            "Self-employed",
        ],
        horizontal=True,
    )

    st.header(
        "Her circumstances"
    )

    mother_income = st.slider(
        "Her monthly income (pre-tax)",
        min_value=0,
        max_value=6000,
        value=0,
        step=25,
    )

    if employment_type == "Self-employed":

        business_expenses = st.slider(
            "Monthly business expenses",
            min_value=0,
            max_value=4000,
            value=0,
            step=25,
        )

        startup_period = st.radio(
            "12-month self-employed start-up period",
            [
                "No",
                "Yes",
            ],
            horizontal=True,
        ) == "Yes"

        gainfully_self_employed = st.radio(
            "Gainfully self-employed",
            [
                "No",
                "Yes",
            ],
            horizontal=True,
        ) == "Yes"

        mif_applies = st.radio(
            "Apply Minimum Income Floor",
            [
                "No",
                "Yes",
            ],
            horizontal=True,
            help=(
                "Relevant only where the claimant is gainfully "
                "self-employed, is outside the start-up period, "
                "and is subject to all work-related requirements."
            ),
        ) == "Yes"

        mif_hours_option = st.radio(
            "MIF expected hours",
            [
                "30 hours",
                "35 hours",
            ],
            horizontal=True,
            help=(
                "30 hours generally corresponds to a lead carer "
                "whose youngest child is aged 3–12. "
                "35 hours generally corresponds to a lead carer "
                "whose youngest child is 13+."
            ),
        )

        mif_hours = (
            MIF_HOURS_30
            if mif_hours_option == "30 hours"
            else MIF_HOURS_35
        )

    else:

        business_expenses = 0.0
        startup_period = False
        gainfully_self_employed = False
        mif_applies = False
        mif_hours = 30

    savings = st.slider(
        "Her savings",
        min_value=0,
        max_value=30_000,
        value=0,
        step=250,
    )

    other_disregarded_cash = st.slider(
        "Other genuinely UC-disregarded cash",
        min_value=0,
        max_value=3000,
        value=0,
        step=25,
        help=(
            "This is added to household income and therefore "
            "increases disposable income, but is not treated "
            "as taxable earnings or UC earnings."
        ),
    )

    st.header(
        "His circumstances"
    )

    father_income = st.slider(
        "His gross annual income",
        min_value=0,
        max_value=250_000,
        value=40_000,
        step=1000,
    )

    shared_care = st.selectbox(
        "Shared care",
        [
            ("0 nights", 0),
            ("52–103 nights", 52),
            ("104–155 nights", 104),
            ("156–174 nights", 156),
            ("175+ nights", 175),
        ],
        format_func=lambda x: x[0],
    )

    shared_care_nights = shared_care[1]

    st.header(
        "Housing"
    )

    rent = st.slider(
        "Monthly rent",
        min_value=500,
        max_value=3500,
        value=1500,
        step=25,
    )

    st.header(
        "Monthly household costs"
    )

    council_tax = st.slider(
        "Council tax",
        min_value=0,
        max_value=500,
        value=0,
        step=10,
    )

    utilities = st.slider(
        "Utilities",
        min_value=0,
        max_value=700,
        value=200,
        step=10,
    )

    food = st.slider(
        "Food",
        min_value=0,
        max_value=1200,
        value=300,
        step=25,
    )

    baby_costs = st.slider(
        "Baby costs",
        min_value=0,
        max_value=1000,
        value=150,
        step=25,
    )

    transport = st.slider(
        "Transport",
        min_value=0,
        max_value=600,
        value=100,
        step=25,
    )


# ============================================================
# 16. CURRENT RESULT
# ============================================================

result = calculate_household(
    mother_income=mother_income,
    employment_type=employment_type.lower(),
    business_expenses=business_expenses,
    startup_period=startup_period,
    gainfully_self_employed=gainfully_self_employed,
    rent=rent,
    bedrooms=bedrooms,
    savings=savings,
    other_disregarded_cash=other_disregarded_cash,
    father_income=father_income,
    shared_care_nights=shared_care_nights,
    council_tax=council_tax,
    utilities=utilities,
    food=food,
    baby_costs=baby_costs,
    transport=transport,
    mif_applies=mif_applies,
    mif_hours=mif_hours,
)


# ============================================================
# 17. TOP SUMMARY
# ============================================================

st.subheader(
    "Current household position"
)

cols = st.columns(4)

cols[0].metric(
    "Net work income",
    money(
        result["net_work_income"]
    ),
    help=(
        "Monthly income after Income Tax "
        "and applicable National Insurance."
    ),
)

cols[1].metric(
    "Total benefits",
    money(
        result["total_benefits"]
    ),
    help=(
        "Universal Credit after any Benefit Cap "
        "reduction plus Child Benefit."
    ),
)

cols[2].metric(
    "CMS / support",
    money(
        result["support"]
    ),
)

cols[3].metric(
    "Money left",
    money(
        result["disposable"]
    ),
)

cols2 = st.columns(4)

cols2[0].metric(
    "Universal Credit",
    money(
        result["actual_uc"]
    ),
)

cols2[1].metric(
    "Child Benefit",
    money(
        result["child_benefit_monthly"]
    ),
)

cols2[2].metric(
    "Monthly rent",
    money(rent),
)

cols2[3].metric(
    "Monthly household costs",
    money(
        result["household_costs"]
    ),
)


# ============================================================
# 18. TAX / NI
# ============================================================

with st.expander(
    "Income tax & National Insurance",
    expanded=False,
):

    work = result["work"]

    if employment_type == "employed":

        st.write(
            f"Annual gross: "
            f"**{money(work['annual_gross'])}**"
        )

        st.write(
            f"Income Tax: "
            f"**-{money(work['annual_tax'])}**"
        )

        st.write(
            f"Employee NI: "
            f"**-{money(work['annual_ni'])}**"
        )

        annual_net = (
            work["annual_gross"]
            - work["annual_tax"]
            - work["annual_ni"]
        )

        st.write(
            f"Annual net: "
            f"**{money(annual_net)}**"
        )

    else:

        st.write(
            f"Annual turnover: "
            f"**{money(work['annual_turnover'])}**"
        )

        st.write(
            f"Business expenses: "
            f"**-{money(work['annual_expenses'])}**"
        )

        st.write(
            f"Annual profit: "
            f"**{money(work['annual_profit'])}**"
        )

        st.write(
            f"Income Tax: "
            f"**-{money(work['annual_tax'])}**"
        )

        st.write(
            f"Class 4 NI: "
            f"**-{money(work['annual_ni'])}**"
        )

        annual_net = (
            work["annual_profit"]
            - work["annual_tax"]
            - work["annual_ni"]
        )

        st.write(
            f"Annual net: "
            f"**{money(annual_net)}**"
        )


# ============================================================
# 19. TOTAL BENEFITS
# ============================================================

st.subheader(
    "Total benefits"
)

benefit_cols = st.columns(3)

benefit_cols[0].metric(
    "Universal Credit",
    money(
        result["actual_uc"]
    ),
)

benefit_cols[1].metric(
    "Child Benefit",
    money(
        result["child_benefit_monthly"]
    ),
)

benefit_cols[2].metric(
    "TOTAL BENEFITS",
    money(
        result["total_benefits"]
    ),
)


# ============================================================
# 20. UNIVERSAL CREDIT
# ============================================================

with st.expander(
    "Universal Credit",
    expanded=False,
):

    uc = result["uc"]

    st.write(
        "Standard allowance: "
        f"**{money(UC_STANDARD_ALLOWANCE_25_PLUS)}**"
    )

    st.write(
        "Child element: "
        f"**{money(UC_CHILD_ELEMENT)}**"
    )

    st.write(
        "Housing element: "
        f"**{money(uc['housing_element'])}**"
    )

    st.write(
        "Maximum UC before earnings: "
        f"**{money(uc['maximum_uc'])}**"
    )

    st.write(
        "Work allowance: "
        f"**{money(uc['work_allowance'])}**"
    )

    st.write(
        "Net earnings used by UC: "
        f"**{money(uc['earnings_used'])}**"
    )

    st.write(
        "55% earnings deduction: "
        f"**-{money(uc['earnings_deduction'])}**"
    )

    st.write(
        "Capital tariff: "
        f"**-{money(uc['capital_tariff'])}**"
    )

    if result["mif_applies"]:

        st.write(
            "MIF net monthly equivalent: "
            f"**{money(uc['mif'])}**"
        )

    if not uc["eligible"]:

        st.error(
            "Savings exceed £16,000, so the model assumes "
            "no Universal Credit."
        )

    else:

        st.write(
            "UC before Benefit Cap: "
            f"**{money(uc['uc_before_cap'])}**"
        )


# ============================================================
# 21. BENEFIT CAP
# ============================================================

with st.expander(
    "Benefit Cap",
    expanded=False,
):

    if result["cap_exempt"]:

        st.success(
            "The £881 net-earnings test is reached, "
            "so the model does not apply the Benefit Cap."
        )

    else:

        st.warning(
            "The Benefit Cap is applying in this scenario."
        )

    st.write(
        "Net earnings for £881 test: "
        f"**{money(result['cap_test_earnings'])}**"
    )

    st.write(
        "Earnings exemption threshold: "
        f"**{money(BENEFIT_CAP_EARNINGS_THRESHOLD)}**"
    )

    st.write(
        "Greater London Benefit Cap: "
        f"**{money(BENEFIT_CAP_GREATER_LONDON)} / month**"
    )

    st.write(
        "UC before cap: "
        f"**{money(result['uc']['uc_before_cap'])}**"
    )

    st.write(
        "Child Benefit: "
        f"**{money(result['child_benefit_monthly'])}**"
    )

    st.write(
        "UC + Child Benefit before cap: "
        f"**{money(result['benefits_before_cap'])}**"
    )

    st.write(
        "Benefit Cap reduction: "
        f"**-{money(result['benefit_cap_reduction'])}**"
    )

    st.caption(
        "Child Benefit is included when determining the amount "
        "of capped benefits. Where the cap applies, the "
        "reduction is taken from a capped benefit such as UC."
    )


# ============================================================
# 22. HOUSING / LHA
# ============================================================

with st.expander(
    "Housing & LHA",
    expanded=True,
):

    st.write(
        f"Property being modelled: **"
        f"{bedrooms} bedroom"
        f"{'' if bedrooms == 1 else 's'}**"
    )

    st.write(
        "Modelled LHA rate: "
        f"**{money(result['lha'])} / month**"
    )

    st.write(
        "Monthly rent: "
        f"**{money(rent)}**"
    )

    st.write(
        "Rent above modelled LHA: "
        f"**{money(result['rent_above_lha'])}**"
    )

    st.warning(
        """
**LHA bedroom entitlement — important disclaimer**

The 1-bedroom / 2-bedroom selector represents the size
of property being rented.

For this post-birth scenario, a lone parent with one child
will generally have a 2-bedroom LHA bedroom entitlement:
one bedroom for the parent and one for the child.

The 1-bedroom option is retained as a financial comparison
for a one-bedroom property. It does not mean that the claimant
is necessarily restricted to the one-bedroom LHA category.

The actual LHA rate depends on the relevant Broad Rental
Market Area and postcode.
"""
    )


# ============================================================
# 23. CHILD MAINTENANCE
# ============================================================

with st.expander(
    "Child Maintenance / support",
    expanded=False,
):

    cms = result["cms"]

    st.write(
        "His gross annual income: "
        f"**{money(father_income)}**"
    )

    st.write(
        "CMS weekly income: "
        f"**{money2(cms['weekly_income'])}**"
    )

    st.write(
        "CMS calculation band: "
        f"**{cms['rate']}**"
    )

    st.write(
        "Indicative CMS: "
        f"**{money(cms['monthly_cms'])} / month**"
    )

    st.write(
        "Minimum support modelled: "
        f"**{money(MINIMUM_SUPPORT)} / month**"
    )

    st.write(
        "Support included in household income: "
        f"**{money(result['support'])} / month**"
    )


# ============================================================
# 24. MIF
# ============================================================

if employment_type == "self-employed":

    with st.expander(
        "Minimum Income Floor",
        expanded=False,
    ):

        mif = calculate_mif(
            mif_hours
        )

        if result["mif_applies"]:

            st.warning(
                "The model is applying the Minimum Income Floor."
            )

        else:

            st.info(
                "The model is not applying the Minimum Income Floor."
            )

        st.write(
            "MIF expected hours: "
            f"**{mif_hours} hours/week**"
        )

        st.write(
            "Gross monthly equivalent: "
            f"**{money(mif['gross_monthly'])}**"
        )

        st.write(
            "Approximate net monthly equivalent: "
            f"**{money(mif['net_monthly'])}**"
        )


# ============================================================
# 25. HOUSEHOLD COSTS
# ============================================================

with st.expander(
    "Monthly household costs",
    expanded=False,
):

    st.write(
        f"Council tax: **{money(council_tax)}**"
    )

    st.write(
        f"Utilities: **{money(utilities)}**"
    )

    st.write(
        f"Food: **{money(food)}**"
    )

    st.write(
        f"Baby costs: **{money(baby_costs)}**"
    )

    st.write(
        f"Transport: **{money(transport)}**"
    )

    st.write(
        "Other genuinely UC-disregarded cash: "
        f"**+{money(other_disregarded_cash)}**"
    )

    st.write(
        "Total household costs: "
        f"**{money(result['household_costs'])}**"
    )


# ============================================================
# 26. GRAPH
#
# Fixed comparison lines:
#   £0 other disregarded cash
#
# Selected scenario line:
#   uses the currently selected other disregarded cash.
#
# Therefore:
# - changing other cash DOES move the selected scenario line
# - it DOES NOT move the fixed comparison lines
# ============================================================

st.subheader(
    "Disposable income vs rent"
)

earnings_levels = [
    0,
    500,
    881,
    1200,
    1600,
]

rents = np.linspace(
    800,
    3000,
    180,
)

fig, ax = plt.subplots(
    figsize=(11, 5.5)
)

# ------------------------------------------------------------
# Fixed comparison lines
# ------------------------------------------------------------

for earnings in earnings_levels:

    disposable_values = []

    for rent_test in rents:

        test_result = calculate_household(
            mother_income=earnings,
            employment_type=employment_type.lower(),
            business_expenses=business_expenses,
            startup_period=startup_period,
            gainfully_self_employed=gainfully_self_employed,
            rent=rent_test,
            bedrooms=bedrooms,
            savings=savings,

            # IMPORTANT:
            # comparison lines always use £0
            other_disregarded_cash=0.0,

            father_income=father_income,
            shared_care_nights=shared_care_nights,
            council_tax=council_tax,
            utilities=utilities,
            food=food,
            baby_costs=baby_costs,
            transport=transport,
            mif_applies=mif_applies,
            mif_hours=mif_hours,
        )

        disposable_values.append(
            test_result["disposable"]
        )

    ax.plot(
        rents,
        disposable_values,
        linewidth=1.8,
        label=(
            f"Comparison — her income "
            f"£{earnings:,.0f}"
        ),
    )


# ------------------------------------------------------------
# Selected scenario line
#
# THIS includes the selected other cash.
# ------------------------------------------------------------

selected_values = []

for rent_test in rents:

    selected_result = calculate_household(
        mother_income=mother_income,
        employment_type=employment_type.lower(),
        business_expenses=business_expenses,
        startup_period=startup_period,
        gainfully_self_employed=gainfully_self_employed,
        rent=rent_test,
        bedrooms=bedrooms,
        savings=savings,

        # IMPORTANT:
        # selected scenario uses selected cash
        other_disregarded_cash=other_disregarded_cash,

        father_income=father_income,
        shared_care_nights=shared_care_nights,
        council_tax=council_tax,
        utilities=utilities,
        food=food,
        baby_costs=baby_costs,
        transport=transport,
        mif_applies=mif_applies,
        mif_hours=mif_hours,
    )

    selected_values.append(
        selected_result["disposable"]
    )

ax.plot(
    rents,
    selected_values,
    linewidth=3.5,
    linestyle="-",
    label=(
        "Selected scenario "
        f"(income £{mother_income:,.0f}"
        f", other cash "
        f"£{other_disregarded_cash:,.0f})"
    ),
)


# ------------------------------------------------------------
# LHA marker
# ------------------------------------------------------------

ax.axvline(
    result["lha"],
    linestyle="--",
    linewidth=2,
    label=(
        f"Modelled LHA "
        f"£{result['lha']:,.0f}"
    ),
)

ax.axhline(
    0,
    linestyle=":",
    linewidth=1,
)

ax.set_xlabel(
    "Monthly rent (£)"
)

ax.set_ylabel(
    "Money left after expenses (£)"
)

ax.set_title(
    "Disposable income vs monthly rent"
)

ax.grid(
    alpha=0.25
)

ax.legend(
    fontsize=8
)

st.pyplot(
    fig,
    use_container_width=True,
)

st.caption(
    "The comparison lines assume £0 of other genuinely "
    "UC-disregarded cash. The selected-scenario line uses "
    "the amount entered above, so changing that amount "
    "moves the selected line."
)


# ============================================================
# 27. INFORMATION
# ============================================================

st.subheader(
    "Information & assumptions"
)

with st.expander(
    "Rules and assumptions",
    expanded=False,
):

    st.markdown(
        f"""
### Model scope

This is a **post-birth model only**.

There is no pregnancy / pre-birth scenario in this version.

The model assumes a lone parent with one child and does not
use the mother's age or the child's age as general scenario
inputs.

### Income Tax — 2026/27

- Personal Allowance: **£{PERSONAL_ALLOWANCE:,.0f}**
- Basic rate: **20%**
- Basic-rate band: **£{BASIC_RATE_BAND:,.0f}**
- Higher rate: **40%**
- Additional-rate threshold: **£{ADDITIONAL_RATE_THRESHOLD:,.0f}**
- Additional rate: **45%**

### Employee National Insurance

- **8%** between £12,570 and £50,270
- **2%** above £50,270

### Universal Credit

- Single claimant aged 25+: **£{UC_STANDARD_ALLOWANCE_25_PLUS:,.2f}/month**
- Child element: **£{UC_CHILD_ELEMENT:,.2f}/month**
- Work allowance with housing costs:
  **£{UC_WORK_ALLOWANCE_HOUSING:,.0f}/month**
- Work allowance without housing costs:
  **£{UC_WORK_ALLOWANCE_NO_HOUSING:,.0f}/month**
- Earnings taper: **55%**

### Savings and Universal Credit

- £6,000 or less: no capital tariff
- £6,000–£16,000: £4.35 per £250 or part thereof
- Above £16,000: normally no Universal Credit

### Benefit Cap — Greater London

- Lone parent with children:
  **£{BENEFIT_CAP_GREATER_LONDON:,.2f}/month**
- Earnings exemption threshold used by this model:
  **£{BENEFIT_CAP_EARNINGS_THRESHOLD:,.0f}/month**

### Child Benefit

- Only / eldest child:
  **£{CHILD_BENEFIT_WEEKLY:.2f}/week**
  in this model.
- High Income Child Benefit Charge starts at:
  **£{CHILD_BENEFIT_HIC_START:,.0f}**
- Full charge at:
  **£{CHILD_BENEFIT_HIC_FULL:,.0f}**

### LHA

Central London scenario rates used:

- 1 bedroom:
  **£{LHA_1_BED_WEEKLY:.2f}/week**
  ≈ **£{LHA_1_BED:,.0f}/month**
- 2 bedrooms:
  **£{LHA_2_BED_WEEKLY:.2f}/week**
  ≈ **£{LHA_2_BED:,.0f}/month**

For a lone parent with one child after birth, the model's
main household scenario is generally the **2-bedroom LHA
entitlement**. The 1-bedroom option is retained as a
financial comparison.

The actual LHA rate depends on the relevant BRMA and
property postcode.

### Self-employment and the Minimum Income Floor

The Minimum Income Floor is relevant specifically to
Universal Credit claimants who are treated as gainfully
self-employed and are subject to all work-related
requirements.

For a lead carer, the child's age can therefore matter:

- **Youngest child under 1:** no work-related requirements;
  MIF does not apply.
- **Youngest child aged 1:** work-focused interview only;
  MIF does not apply.
- **Youngest child aged 2:** work preparation;
  MIF does not apply.
- **Youngest child aged 3–12:** all work-related requirements;
  the expected working week is generally **30 hours**.
- **Youngest child aged 13+:** all work-related requirements;
  the expected working week is generally **35 hours**.

This app does not force a child-age input into the main
scenario. Instead, the self-employment section lets the
user explicitly model whether the MIF applies and whether
the relevant expected-hours assumption is 30 or 35 hours.

The MIF also does not normally apply during the recognised
self-employed start-up period.

### Other genuinely UC-disregarded cash

The "Other genuinely UC-disregarded cash" input is treated
separately from employment/self-employment earnings.

It:

- **is added to household income**
- **increases disposable income**
- **is not taxed in this model**
- **does not increase the UC earnings figure**
- **does not trigger the 55% UC earnings taper**

On the graph, the fixed comparison lines use £0 for this
input, while the selected-scenario line uses the amount
currently selected.

### Child Maintenance

CMS is shown as an indicative calculation based on the
father's gross annual income and selected shared-care band.

The model uses **£{MINIMUM_SUPPORT:,.0f}/month** as its minimum
support floor for the household scenario.

### Important

This is a planning model rather than an official DWP, HMRC
or Child Maintenance Service calculation.

Actual entitlement can depend on the claimant's assessment
period, exact earnings, pension contributions, capital,
household circumstances, childcare arrangements, housing
circumstances, local authority rules and information held
by the relevant authority.
"""
    )
