import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

# ============================================================
# SINGLE PARENT FINANCIAL MODEL
# 2026/27 — GREATER LONDON
#
# POST-BIRTH ONLY
#
# Childcare is NOT modelled.
# Childcare information is included in the information section.
#
# "Other genuinely UC-disregarded cash" is retained.
# ============================================================

st.set_page_config(
    page_title="Single Parent Financial Model",
    page_icon="£",
    layout="wide",
)

# ============================================================
# 1. FIXED 2026/27 RATES
# ============================================================

PERSONAL_ALLOWANCE = 12_570
BASIC_RATE_BAND = 37_700
HIGHER_RATE_THRESHOLD = 50_270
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
UC_STANDARD_ALLOWANCE_UNDER_25 = 338.58
UC_STANDARD_ALLOWANCE_25_PLUS = 424.90

UC_CHILD_ELEMENT = 303.94
UC_TAPER = 0.55

UC_WORK_ALLOWANCE_HOUSING = 427.00
UC_WORK_ALLOWANCE_NO_HOUSING = 710.00

UC_CAPITAL_DISREGARD = 6_000
UC_CAPITAL_LIMIT = 16_000
UC_TARIFF_RATE = 4.35

# Benefit Cap — Greater London
BENEFIT_CAP_LONDON_WITH_CHILDREN = 2_110.25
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

# CMS / support assumption
MINIMUM_SUPPORT = 400.00

# Minimum Income Floor
NATIONAL_LIVING_WAGE = 12.71
MIF_HOURS_LEAD_CARER_3_TO_12 = 30
MIF_HOURS_DEFAULT = 35
MIF_WEEKS_PER_YEAR = 52

# Childcare — information only
UC_CHILDCARE_PROPORTION = 0.85
UC_CHILDCARE_MAX_1_CHILD = 1_071.09
UC_CHILDCARE_MAX_2_PLUS = 1_836.16


# ============================================================
# 2. FORMATTING
# ============================================================

def money(x):
    return f"£{x:,.0f}"


def money2(x):
    return f"£{x:,.2f}"


# ============================================================
# 3. INCOME TAX
# ============================================================

def calculate_income_tax(gross):
    gross = max(0, gross)

    if gross <= 100_000:
        allowance = PERSONAL_ALLOWANCE
    else:
        allowance_reduction = (gross - 100_000) / 2
        allowance = max(
            0,
            PERSONAL_ALLOWANCE - allowance_reduction,
        )

    taxable = max(
        0,
        gross - allowance,
    )

    basic_taxable = min(
        taxable,
        BASIC_RATE_BAND,
    )

    basic_tax = basic_taxable * BASIC_RATE

    higher_band_limit = max(
        0,
        ADDITIONAL_RATE_THRESHOLD - allowance,
    )

    higher_taxable = max(
        0,
        min(
            taxable,
            higher_band_limit,
        ) - BASIC_RATE_BAND,
    )

    higher_tax = higher_taxable * HIGHER_RATE

    additional_taxable = max(
        0,
        taxable - higher_band_limit,
    )

    additional_tax = (
        additional_taxable
        * ADDITIONAL_RATE
    )

    return {
        "allowance": allowance,
        "taxable": taxable,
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
    gross = max(0, gross)

    main_band = min(
        max(
            0,
            gross - EMPLOYEE_NI_PRIMARY_THRESHOLD,
        ),
        EMPLOYEE_NI_UPPER_LIMIT
        - EMPLOYEE_NI_PRIMARY_THRESHOLD,
    )

    upper_band = max(
        0,
        gross - EMPLOYEE_NI_UPPER_LIMIT,
    )

    main_ni = (
        main_band
        * EMPLOYEE_NI_MAIN_RATE
    )

    upper_ni = (
        upper_band
        * EMPLOYEE_NI_UPPER_RATE
    )

    return {
        "total": main_ni + upper_ni,
        "main": main_ni,
        "upper": upper_ni,
    }


# ============================================================
# 5. SELF-EMPLOYED NI
# ============================================================

def calculate_self_employed_ni(profit):
    profit = max(0, profit)

    main_band = min(
        max(
            0,
            profit - SE_CLASS4_LOWER_LIMIT,
        ),
        SE_CLASS4_UPPER_LIMIT
        - SE_CLASS4_LOWER_LIMIT,
    )

    upper_band = max(
        0,
        profit - SE_CLASS4_UPPER_LIMIT,
    )

    main_ni = (
        main_band
        * SE_CLASS4_MAIN_RATE
    )

    upper_ni = (
        upper_band
        * SE_CLASS4_UPPER_RATE
    )

    return {
        "total": main_ni + upper_ni,
        "main": main_ni,
        "upper": upper_ni,
    }


# ============================================================
# 6. EMPLOYED INCOME
# ============================================================

def calculate_employed_income(monthly_gross):
    annual_gross = monthly_gross * 12

    tax = calculate_income_tax(
        annual_gross
    )

    ni = calculate_employee_ni(
        annual_gross
    )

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
    annual_turnover = monthly_turnover * 12
    annual_expenses = monthly_expenses * 12

    annual_profit = max(
        0,
        annual_turnover - annual_expenses,
    )

    tax = calculate_income_tax(
        annual_profit
    )

    ni = calculate_self_employed_ni(
        annual_profit
    )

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
# 8. UC STANDARD ALLOWANCE
# ============================================================

def get_standard_allowance(claimant_age):
    if claimant_age >= 25:
        return UC_STANDARD_ALLOWANCE_25_PLUS

    return UC_STANDARD_ALLOWANCE_UNDER_25


# ============================================================
# 9. MINIMUM INCOME FLOOR
# ============================================================

def mif_expected_hours(youngest_child_age):
    """
    Post-birth lone-parent rules:

    Under 1: no work-related requirements -> no MIF
    Age 1: work-focused interview -> no MIF
    Age 2: work preparation -> no MIF
    Age 3-12: all requirements, 30 hours -> MIF
    Age 13+: all requirements, 35 hours -> MIF
    """

    if youngest_child_age < 3:
        return None

    if youngest_child_age <= 12:
        return MIF_HOURS_LEAD_CARER_3_TO_12

    return MIF_HOURS_DEFAULT


def calculate_mif(expected_hours):

    if expected_hours is None:
        return None

    gross_annual = (
        NATIONAL_LIVING_WAGE
        * expected_hours
        * MIF_WEEKS_PER_YEAR
    )

    gross_monthly = (
        gross_annual / 12
    )

    tax = calculate_income_tax(
        gross_annual
    )

    ni = calculate_employee_ni(
        gross_annual
    )

    net_annual = (
        gross_annual
        - tax["total"]
        - ni["total"]
    )

    return {
        "expected_hours": expected_hours,
        "gross_annual": gross_annual,
        "gross_monthly": gross_monthly,
        "net_annual": net_annual,
        "net_monthly": net_annual / 12,
    }


# ============================================================
# 10. CHILD BENEFIT
# ============================================================

def calculate_child_benefit(
    adjusted_net_income
):
    if adjusted_net_income <= CHILD_BENEFIT_HIC_START:
        charge = 0

    elif adjusted_net_income >= CHILD_BENEFIT_HIC_FULL:
        charge = CHILD_BENEFIT_ANNUAL

    else:
        excess = (
            adjusted_net_income
            - CHILD_BENEFIT_HIC_START
        )

        charge = (
            CHILD_BENEFIT_ANNUAL
            * (excess / 20_000)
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
# 11. CMS
# ============================================================

def calculate_cms(
    father_gross_annual,
    shared_care_nights=0,
):
    weekly_income = min(
        max(
            0,
            father_gross_annual,
        ) / 52,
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
            7
            + 0.17
            * (weekly_income - 100)
        )

        rate = "Reduced rate"

    elif weekly_income <= 800:

        weekly_cms = (
            weekly_income
            * 0.12
        )

        rate = "Basic rate"

    else:

        weekly_cms = (
            800 * 0.12
            + (weekly_income - 800)
            * 0.09
        )

        rate = "Basic Plus"

    # Flat rate + 52 or more nights
    # gives nil liability.
    if rate == "Flat rate":

        if shared_care_nights >= 52:
            weekly_cms = 0.0

    elif rate in (
        "Reduced rate",
        "Basic rate",
        "Basic Plus",
    ):

        if (
            52
            <= shared_care_nights
            <= 103
        ):
            weekly_cms *= 6 / 7

        elif (
            104
            <= shared_care_nights
            <= 155
        ):
            weekly_cms *= 5 / 7

        elif (
            156
            <= shared_care_nights
            <= 174
        ):
            weekly_cms *= 4 / 7

        elif shared_care_nights >= 175:

            weekly_cms = max(
                0,
                weekly_cms * 0.5 - 7,
            )

    monthly_cms = (
        weekly_cms
        * 52
        / 12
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
# 12. LHA
# ============================================================

def get_lha(bedrooms):

    if bedrooms == 1:
        return LHA_1_BED

    return LHA_2_BED


# ============================================================
# 13. CAPITAL TARIFF
# ============================================================

def calculate_capital_tariff(savings):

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

    return (
        units
        * UC_TARIFF_RATE
    )


# ============================================================
# 14. WORK ALLOWANCE
# ============================================================

def get_work_allowance(
    housing_element
):
    if housing_element > 0:
        return UC_WORK_ALLOWANCE_HOUSING

    return UC_WORK_ALLOWANCE_NO_HOUSING


# ============================================================
# 15. UNIVERSAL CREDIT
# ============================================================

def calculate_uc(
    net_earnings,
    rent,
    bedrooms,
    savings,
    claimant_age,
    apply_mif=False,
    mif_net_monthly=0,
):

    capital_tariff = (
        calculate_capital_tariff(
            savings
        )
    )

    lha = get_lha(
        bedrooms
    )

    housing_element = min(
        rent,
        lha,
    )

    standard_allowance = (
        get_standard_allowance(
            claimant_age
        )
    )

    child_element = (
        UC_CHILD_ELEMENT
    )

    if capital_tariff is None:

        return {
            "eligible": False,
            "standard_allowance": (
                standard_allowance
            ),
            "child_element": (
                child_element
            ),
            "maximum_uc": 0,
            "housing_element": 0,
            "work_allowance": 0,
            "earnings_used": net_earnings,
            "earnings_deduction": 0,
            "capital_tariff": 0,
            "uc_before_cap": 0,
            "mif": 0,
            "lha": lha,
        }

    maximum_uc = (
        standard_allowance
        + housing_element
        + child_element
    )

    if apply_mif:

        earnings_used = max(
            net_earnings,
            mif_net_monthly,
        )

    else:

        earnings_used = net_earnings

    work_allowance = (
        get_work_allowance(
            housing_element
        )
    )

    earnings_above_allowance = max(
        0,
        earnings_used
        - work_allowance,
    )

    earnings_deduction = (
        earnings_above_allowance
        * UC_TAPER
    )

    uc_before_cap = max(
        0,
        maximum_uc
        - earnings_deduction
        - capital_tariff,
    )

    return {
        "eligible": True,
        "standard_allowance": (
            standard_allowance
        ),
        "child_element": (
            child_element
        ),
        "maximum_uc": maximum_uc,
        "housing_element": (
            housing_element
        ),
        "work_allowance": (
            work_allowance
        ),
        "earnings_used": earnings_used,
        "earnings_deduction": (
            earnings_deduction
        ),
        "capital_tariff": (
            capital_tariff
        ),
        "uc_before_cap": (
            uc_before_cap
        ),
        "mif": (
            mif_net_monthly
            if apply_mif
            else 0
        ),
        "lha": lha,
    }


# ============================================================
# 16. HOUSEHOLD CALCULATION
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
    claimant_age,
    youngest_child_age,
    council_tax,
    utilities,
    food,
    baby_costs,
    transport,
):

    # --------------------------------------------------------
    # Work income
    # --------------------------------------------------------

    if employment_type == "employed":

        work = calculate_employed_income(
            mother_income
        )

        net_work_income = (
            work["monthly_net"]
        )

        uc_earnings = (
            net_work_income
        )

        mif = None
        mif_applies = False

    else:

        work = (
            calculate_self_employed_income(
                mother_income,
                business_expenses,
            )
        )

        net_work_income = (
            work["monthly_net"]
        )

        uc_earnings = (
            net_work_income
        )

        expected_hours = (
            mif_expected_hours(
                youngest_child_age
            )
        )

        mif = calculate_mif(
            expected_hours
        )

        mif_applies = (
            gainfully_self_employed
            and not startup_period
            and mif is not None
        )

    # --------------------------------------------------------
    # CMS
    # --------------------------------------------------------

    cms = calculate_cms(
        father_gross_annual=(
            father_income
        ),
        shared_care_nights=(
            shared_care_nights
        ),
    )

    support = cms["support"]

    # --------------------------------------------------------
    # UC
    # --------------------------------------------------------

    mif_amount = (
        mif["net_monthly"]
        if mif_applies
        else 0
    )

    uc = calculate_uc(
        net_earnings=uc_earnings,
        rent=rent,
        bedrooms=bedrooms,
        savings=savings,
        claimant_age=claimant_age,
        apply_mif=mif_applies,
        mif_net_monthly=mif_amount,
    )

    # --------------------------------------------------------
    # Child Benefit
    # --------------------------------------------------------

    if employment_type == "employed":

        cb_income = (
            work["annual_gross"]
        )

    else:

        cb_income = (
            work["annual_profit"]
        )

    child_benefit = (
        calculate_child_benefit(
            cb_income
        )
    )

    child_benefit_monthly = (
        child_benefit[
            "net_monthly"
        ]
    )

    # --------------------------------------------------------
    # Benefit Cap
    # --------------------------------------------------------

    cap_test_earnings = (
        net_work_income
    )

    cap_exempt = (
        cap_test_earnings
        >= BENEFIT_CAP_EARNINGS_THRESHOLD
    )

    benefit_cap_applies = (
        not cap_exempt
    )

    benefits_before_cap = (
        uc["uc_before_cap"]
        + child_benefit_monthly
    )

    if benefit_cap_applies:

        benefit_cap_reduction = max(
            0,
            benefits_before_cap
            - BENEFIT_CAP_LONDON_WITH_CHILDREN,
        )

    else:

        benefit_cap_reduction = 0

    actual_uc = max(
        0,
        uc["uc_before_cap"]
        - benefit_cap_reduction,
    )

    total_benefits = (
        actual_uc
        + child_benefit_monthly
    )

    # --------------------------------------------------------
    # Total income
    # --------------------------------------------------------

    total_income = (
        net_work_income
        + total_benefits
        + support
        + other_disregarded_cash
    )

    # --------------------------------------------------------
    # Housing
    # --------------------------------------------------------

    lha = uc["lha"]

    rent_above_lha = max(
        0,
        rent - lha,
    )

    # --------------------------------------------------------
    # Household costs
    # --------------------------------------------------------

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
        "net_work_income": (
            net_work_income
        ),
        "uc_earnings": (
            uc_earnings
        ),
        "mif": mif,
        "mif_applies": (
            mif_applies
        ),
        "cms": cms,
        "support": support,
        "uc": uc,
        "child_benefit": (
            child_benefit
        ),
        "child_benefit_monthly": (
            child_benefit_monthly
        ),
        "total_benefits": (
            total_benefits
        ),
        "cap_test_earnings": (
            cap_test_earnings
        ),
        "cap_exempt": (
            cap_exempt
        ),
        "benefit_cap_applies": (
            benefit_cap_applies
        ),
        "benefits_before_cap": (
            benefits_before_cap
        ),
        "benefit_cap_reduction": (
            benefit_cap_reduction
        ),
        "actual_uc": actual_uc,
        "lha": lha,
        "rent_above_lha": (
            rent_above_lha
        ),
        "household_costs": (
            household_costs
        ),
        "total_outgoings": (
            total_outgoings
        ),
        "total_income": (
            total_income
        ),
        "disposable": disposable,
    }


# ============================================================
# 17. UI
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


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.header("Scenario")

    # NO PREGNANCY / BEFORE-BIRTH OPTION.
    # This model is permanently post-birth.

    claimant_age = st.number_input(
        "Her age",
        min_value=16,
        max_value=70,
        value=30,
        step=1,
        help=(
            "Used to determine the UC standard allowance."
        ),
    )

    youngest_child_age = st.number_input(
        "Youngest child's age",
        min_value=0,
        max_value=19,
        value=0,
        step=1,
        help=(
            "Used for Minimum Income Floor rules."
        ),
    )

    bedrooms = st.radio(
        "Property size being modelled",
        [1, 2],
        index=1,
        format_func=lambda x:
            f"{x} bedroom",
    )

    employment_type = st.radio(
        "Work status",
        ["Employed", "Self-employed"],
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
            ["No", "Yes"],
            horizontal=True,
        ) == "Yes"

        gainfully_self_employed = st.radio(
            "Gainfully self-employed",
            ["No", "Yes"],
            horizontal=True,
        ) == "Yes"

    else:

        business_expenses = 0
        startup_period = False
        gainfully_self_employed = False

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
            "Only use this for money which genuinely has "
            "no UC earnings treatment. Do not use it for "
            "undeclared taxable earnings."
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

    shared_care_nights = (
        shared_care[1]
    )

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
# POST-BIRTH ONLY
# ============================================================

child_present = True


# ============================================================
# CALCULATE
# ============================================================

result = calculate_household(
    mother_income=mother_income,
    employment_type=(
        employment_type
        .lower()
        .replace("-", "_")
    ),
    business_expenses=(
        business_expenses
    ),
    startup_period=(
        startup_period
    ),
    gainfully_self_employed=(
        gainfully_self_employed
    ),
    rent=rent,
    bedrooms=bedrooms,
    savings=savings,
    other_disregarded_cash=(
        other_disregarded_cash
    ),
    father_income=father_income,
    shared_care_nights=(
        shared_care_nights
    ),
    claimant_age=claimant_age,
    youngest_child_age=(
        youngest_child_age
    ),
    council_tax=council_tax,
    utilities=utilities,
    food=food,
    baby_costs=baby_costs,
    transport=transport,
)


# ============================================================
# TOP SUMMARY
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
        "Per month after Income Tax "
        "and applicable NI."
    ),
)

cols[1].metric(
    "Total benefits",
    money(
        result["total_benefits"]
    ),
    help=(
        "Universal Credit after any "
        "Benefit Cap reduction + "
        "Child Benefit."
    ),
)

cols[2].metric(
    "CMS / support",
    money(
        result["support"]
    ),
)

if result["disposable"] >= 0:

    cols[3].metric(
        "Money left",
        money(
            result["disposable"]
        ),
    )

else:

    cols[3].metric(
        "Monthly shortfall",
        money(
            abs(result["disposable"])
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
# WORK INCOME
# ============================================================

with st.expander(
    "Income tax & National Insurance",
    expanded=False,
):

    work = result["work"]

    if employment_type == "Employed":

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
# TOTAL BENEFITS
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
        result[
            "child_benefit_monthly"
        ]
    ),
)

benefit_cols[2].metric(
    "TOTAL BENEFITS",
    money(
        result[
            "total_benefits"
        ]
    ),
)


# ============================================================
# UNIVERSAL CREDIT
# ============================================================

with st.expander(
    "Universal Credit",
    expanded=False,
):

    uc = result["uc"]

    if not uc["eligible"]:

        st.error(
            "Savings exceed £16,000, so the model "
            "assumes no Universal Credit."
        )

    else:

        st.write(
            f"Standard allowance: "
            f"**{money2(uc['standard_allowance'])}**"
        )

        st.write(
            f"Child element: "
            f"**{money2(uc['child_element'])}**"
        )

        st.write(
            f"Housing element: "
            f"**{money2(uc['housing_element'])}**"
        )

        st.write(
            f"Maximum UC before earnings: "
            f"**{money(uc['maximum_uc'])}**"
        )

        st.write(
            f"Work allowance: "
            f"**{money(uc['work_allowance'])}**"
        )

        st.write(
            f"Net earnings used by UC: "
            f"**{money(uc['earnings_used'])}**"
        )

        st.write(
            f"55% earnings deduction: "
            f"**-{money(uc['earnings_deduction'])}**"
        )

        st.write(
            f"Capital tariff: "
            f"**-{money2(uc['capital_tariff'])}**"
        )

        st.write(
            f"UC before Benefit Cap: "
            f"**{money(uc['uc_before_cap'])}**"
        )


# ============================================================
# BENEFIT CAP
# ============================================================

with st.expander(
    "Benefit Cap",
    expanded=False,
):

    if result["cap_exempt"]:

        st.success(
            "The £881 net-earnings test is reached, "
            "so the Benefit Cap does not apply."
        )

    else:

        st.warning(
            "The Benefit Cap is applying in this scenario."
        )

    st.write(
        f"Net earnings for £881 test: "
        f"**{money(result['cap_test_earnings'])}**"
    )

    st.write(
        f"Earnings exemption threshold: "
        f"**{money(BENEFIT_CAP_EARNINGS_THRESHOLD)}**"
    )

    st.write(
        f"Greater London Benefit Cap: "
        f"**{money2(BENEFIT_CAP_LONDON_WITH_CHILDREN)} / month**"
    )

    st.write(
        f"UC before cap: "
        f"**{money(result['uc']['uc_before_cap'])}**"
    )

    st.write(
        f"Child Benefit: "
        f"**{money(result['child_benefit_monthly'])}**"
    )

    st.write(
        f"UC + Child Benefit before cap: "
        f"**{money(result['benefits_before_cap'])}**"
    )

    st.write(
        f"Benefit Cap reduction: "
        f"**-{money(result['benefit_cap_reduction'])}**"
    )

    st.caption(
        "Child Benefit counts towards the Benefit Cap. "
        "The Child Benefit payment itself is not reduced; "
        "where the cap applies, the reduction is taken from "
        "a capped benefit such as Universal Credit."
    )


# ============================================================
# HOUSING / LHA
# ============================================================

with st.expander(
    "Housing & LHA",
    expanded=True,
):

    st.write(
        f"Property being modelled: "
        f"**{bedrooms} bedroom**"
    )

    st.write(
        f"Modelled LHA rate: "
        f"**{money(result['lha'])} / month**"
    )

    st.write(
        f"Monthly rent: "
        f"**{money(rent)}**"
    )

    st.write(
        f"Rent above modelled LHA: "
        f"**{money(result['rent_above_lha'])}**"
    )

    st.info(
        """
**LHA bedroom entitlement**

This is a post-birth model.

The 1-bedroom / 2-bedroom selector represents the
size of property being rented.

For a single mother with one baby, the household will
generally have a 2-bedroom LHA entitlement: one bedroom
for herself and one for the child.

The 1-bedroom option is retained as a financial comparison
for what happens if she rents a one-bedroom property.

The actual LHA rate depends on the relevant Broad Rental
Market Area (BRMA) and therefore the property's postcode.

The Central London figures used here are scenario assumptions.
"""
    )


# ============================================================
# CMS
# ============================================================

with st.expander(
    "Child Maintenance / support",
    expanded=False,
):

    cms = result["cms"]

    st.write(
        f"His gross annual income: "
        f"**{money(father_income)}**"
    )

    st.write(
        f"CMS weekly income: "
        f"**{money2(cms['weekly_income'])}**"
    )

    st.write(
        f"CMS calculation band: "
        f"**{cms['rate']}**"
    )

    st.write(
        f"Indicative CMS: "
        f"**{money(cms['monthly_cms'])} / month**"
    )

    st.write(
        f"Minimum support modelled: "
        f"**{money(MINIMUM_SUPPORT)} / month**"
    )

    st.write(
        f"Support included in household income: "
        f"**{money(result['support'])} / month**"
    )

    if (
        cms["rate"] == "Flat rate"
        and shared_care_nights >= 52
    ):

        st.info(
            "Flat rate plus 52 or more nights of "
            "shared care means no CMS liability "
            "for that child."
        )


# ============================================================
# MINIMUM INCOME FLOOR
# ============================================================

if employment_type == "Self-employed":

    with st.expander(
        "Minimum Income Floor",
        expanded=False,
    ):

        mif = result["mif"]

        if result["mif_applies"]:

            st.warning(
                "The model is applying the Minimum Income Floor."
            )

        elif mif is None:

            st.success(
                "The Minimum Income Floor does not apply "
                "because the youngest child is under 3."
            )

        else:

            st.info(
                "The model is not applying the Minimum Income Floor."
            )

        if mif is not None:

            st.write(
                f"Expected hours: "
                f"**{mif['expected_hours']} per week**"
            )

            st.write(
                f"Gross monthly equivalent: "
                f"**{money(mif['gross_monthly'])}**"
            )

            st.write(
                f"Approximate net monthly equivalent: "
                f"**{money(mif['net_monthly'])}**"
            )


# ============================================================
# HOUSEHOLD COSTS
# ============================================================

with st.expander(
    "Monthly household costs",
    expanded=False,
):

    st.write(
        f"Council tax: "
        f"**{money(council_tax)}**"
    )

    st.write(
        f"Utilities: "
        f"**{money(utilities)}**"
    )

    st.write(
        f"Food: "
        f"**{money(food)}**"
    )

    st.write(
        f"Baby costs: "
        f"**{money(baby_costs)}**"
    )

    st.write(
        f"Transport: "
        f"**{money(transport)}**"
    )

    st.write(
        f"Total household costs: "
        f"**{money(result['household_costs'])}**"
    )


# ============================================================
# GRAPH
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

for earnings in earnings_levels:

    disposable_values = []

    for rent_test in rents:

        test_result = calculate_household(
            mother_income=earnings,
            employment_type=(
                employment_type
                .lower()
                .replace("-", "_")
            ),
            business_expenses=(
                business_expenses
            ),
            startup_period=(
                startup_period
            ),
            gainfully_self_employed=(
                gainfully_self_employed
            ),
            rent=rent_test,
            bedrooms=bedrooms,
            savings=savings,
            other_disregarded_cash=(
                other_disregarded_cash
            ),
            father_income=father_income,
            shared_care_nights=(
                shared_care_nights
            ),
            claimant_age=claimant_age,
            youngest_child_age=(
                youngest_child_age
            ),
            council_tax=council_tax,
            utilities=utilities,
            food=food,
            baby_costs=baby_costs,
            transport=transport,
        )

        disposable_values.append(
            test_result["disposable"]
        )

    ax.plot(
        rents,
        disposable_values,
        linewidth=2,
        label=(
            f"Her income input "
            f"£{earnings:,.0f}"
        ),
    )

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

ax.grid(
    alpha=0.25
)

ax.legend()

st.pyplot(
    fig,
    use_container_width=True,
)

plt.close(fig)


# ============================================================
# INFORMATION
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

This model is **post-birth only**.

There is no pregnancy / pre-birth scenario.

The model assumes one child is present in the household.

---

### Income Tax — 2026/27

- Personal Allowance: **£12,570**
- Basic rate: **20%**
- Basic-rate band: **£37,700**
- Higher-rate threshold: **£50,270**
- Higher rate: **40%**
- Additional-rate threshold: **£125,140**
- Additional rate: **45%**

---

### Employee National Insurance

- 8% between £12,570 and £50,270
- 2% above £50,270

---

### Universal Credit

- Single claimant aged 25+: **£{UC_STANDARD_ALLOWANCE_25_PLUS:,.2f}/month**
- Single claimant under 25: **£{UC_STANDARD_ALLOWANCE_UNDER_25:,.2f}/month**
- Child element: **£{UC_CHILD_ELEMENT:,.2f}/month**
- Work allowance with housing costs: **£{UC_WORK_ALLOWANCE_HOUSING:,.0f}/month**
- Work allowance without housing costs: **£{UC_WORK_ALLOWANCE_NO_HOUSING:,.0f}/month**
- Earnings taper: **55%**

Because this is a post-birth model and the claimant is
responsible for a child, a work allowance is included.

---

### Minimum Income Floor

The Minimum Income Floor does not automatically apply
to a lone parent with a baby.

Broadly:

- Under 1: no work-related requirements — no MIF
- Age 1: work-focused interview — no MIF
- Age 2: work preparation — no MIF
- Age 3–12: all requirements — 30 hours — MIF
- Age 13+: all requirements — 35 hours — MIF

---

### Benefit Cap — Greater London

- Lone parent with children: **£{BENEFIT_CAP_LONDON_WITH_CHILDREN:,.2f}/month**
- Net earnings exemption used by this model: **£{BENEFIT_CAP_EARNINGS_THRESHOLD:,.0f}/month**
- Child Benefit counts towards the Benefit Cap.

---

### Child Benefit

- Only / eldest child: **£{CHILD_BENEFIT_WEEKLY:.2f}/week**
- Annual amount in this model: **£{CHILD_BENEFIT_ANNUAL:,.2f}**

High Income Child Benefit Charge:

- Begins at adjusted net income of **£60,000**
- Full charge at **£80,000**

---

### Savings and Universal Credit

- £6,000 or less: no capital tariff
- £6,000–£16,000: £4.35 per £250 or part thereof
- Above £16,000: normally no Universal Credit

---

### Central London LHA scenario rates

- 1 bedroom: **£{LHA_1_BED_WEEKLY:.2f}/week**
- 1 bedroom: approximately **£{LHA_1_BED:,.0f}/month**
- 2 bedrooms: **£{LHA_2_BED_WEEKLY:.2f}/week**
- 2 bedrooms: approximately **£{LHA_2_BED:,.0f}/month**

The actual applicable LHA rate depends on the property's
Broad Rental Market Area and postcode.

---

### LHA bedroom entitlement

Once the baby is born, a single mother with one baby will
generally have a **2-bedroom LHA entitlement**:

- one bedroom for herself
- one bedroom for the child

The 1-bedroom option is retained as a financial comparison
for renting a one-bedroom property.

---

### Child Maintenance Service

The model uses the CMS formula as a planning approximation.

- Flat rate: £7/week
- Reduced rate: £7 + 17% of income over £100/week
- Basic rate: 12% of gross weekly income
- Basic Plus: 12% of the first £800/week plus 9% above £800
- Shared-care reductions are applied according to nights.
- Flat rate plus 52+ nights of shared care gives nil liability.

The model also uses a **£400/month minimum support assumption**.
This is a modelling assumption, not a CMS rule.

---

### Other genuinely UC-disregarded cash

This input is deliberately retained.

Only use it for money that genuinely receives disregarded
treatment under the relevant Universal Credit rules.

It should not be used to hide or reclassify taxable earnings.

---

### Childcare — information only

**Childcare is NOT modelled in this calculator.**

The model does not add childcare costs to household
outgoings and does not add the Universal Credit childcare
element to income.

For information, Universal Credit can cover **85% of eligible
registered childcare costs**, subject to the applicable maximum.

The modelled information is:

- 85% of eligible childcare costs
- Maximum for one child: **£{UC_CHILDCARE_MAX_1_CHILD:,.2f}/month**
- Maximum for two or more children: **£{UC_CHILDCARE_MAX_2_PLUS:,.2f}/month**

This information has **no effect on the calculations**.

---

### Council Tax

Council Tax Reduction is not separately modelled.

Enter the amount of Council Tax actually expected to be paid
after any applicable reduction.

---

### Pension contributions

Pension contributions are not separately modelled.

---

### Important

This is a planning model, not an official DWP, HMRC or CMS
calculation.

Actual entitlement can depend on:

- assessment-period timing
- actual cash received
- pension contributions
- self-employment circumstances
- household composition
- capital rules
- local housing allowance area
- Council Tax Reduction
- CMS income information
- other benefits or deductions
- individual DWP / HMRC decisions

Use the model for scenario comparison rather than treating
its output as a formal entitlement decision.
"""
    )
