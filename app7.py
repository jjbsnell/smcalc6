import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

# ============================================================
# SINGLE PARENT FINANCIAL MODEL
# 2026/27 — GREATER LONDON
#
# IMPORTANT:
# - Post-birth model only.
# - No pregnancy / before-birth scenario.
# - No age input for mother or child.
# - NO Minimum Income Floor calculation.
# - MIF is mentioned ONLY in the Information section.
# - "Other genuinely UC-disregarded cash" is included in
#   household income but is not taxed or treated as UC earnings.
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

UC_STANDARD_ALLOWANCE = 424.90
UC_CHILD_ELEMENT = 303.94
UC_TAPER = 0.55

UC_WORK_ALLOWANCE_HOUSING = 427.00
UC_WORK_ALLOWANCE_NO_HOUSING = 710.00

UC_CAPITAL_DISREGARD = 6_000
UC_CAPITAL_LIMIT = 16_000
UC_TARIFF_RATE = 4.35

BENEFIT_CAP_GREATER_LONDON = 2_110.25
BENEFIT_CAP_EARNINGS_THRESHOLD = 881.00

CHILD_BENEFIT_WEEKLY = 27.05
CHILD_BENEFIT_ANNUAL = CHILD_BENEFIT_WEEKLY * 52

CHILD_BENEFIT_HIC_START = 60_000
CHILD_BENEFIT_HIC_FULL = 80_000

# These are the Central London scenario LHA rates used by the model.
LHA_1_BED_WEEKLY = 331.39
LHA_2_BED_WEEKLY = 412.86

LHA_1_BED = LHA_1_BED_WEEKLY * 52 / 12
LHA_2_BED = LHA_2_BED_WEEKLY * 52 / 12

# This is a modelling assumption, not a statutory CMS minimum.
MINIMUM_SUPPORT = 400.00

NATIONAL_LIVING_WAGE = 12.71

# UC childcare rates for information only.
UC_CHILDCARE_PROPORTION = 0.85
UC_CHILDCARE_MAX_1_CHILD = 1_071.09
UC_CHILDCARE_MAX_2_PLUS = 1_836.16


# ============================================================
# 2. DISPLAY HELPERS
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
            PERSONAL_ALLOWANCE - allowance_reduction
        )

    taxable = max(0, gross - allowance)

    basic_taxable = min(taxable, BASIC_RATE_BAND)
    basic_tax = basic_taxable * BASIC_RATE

    higher_band_limit = max(
        0,
        ADDITIONAL_RATE_THRESHOLD - allowance
    )

    higher_taxable = max(
        0,
        min(taxable, higher_band_limit) - BASIC_RATE_BAND
    )

    higher_tax = higher_taxable * HIGHER_RATE

    additional_taxable = max(
        0,
        taxable - higher_band_limit
    )

    additional_tax = additional_taxable * ADDITIONAL_RATE

    return {
        "allowance": allowance,
        "taxable": taxable,
        "total": basic_tax + higher_tax + additional_tax,
    }


# ============================================================
# 4. EMPLOYEE NATIONAL INSURANCE
# ============================================================

def calculate_employee_ni(gross):
    gross = max(0, gross)

    main_band = min(
        max(0, gross - EMPLOYEE_NI_PRIMARY_THRESHOLD),
        EMPLOYEE_NI_UPPER_LIMIT - EMPLOYEE_NI_PRIMARY_THRESHOLD,
    )

    upper_band = max(
        0,
        gross - EMPLOYEE_NI_UPPER_LIMIT
    )

    main_ni = main_band * EMPLOYEE_NI_MAIN_RATE
    upper_ni = upper_band * EMPLOYEE_NI_UPPER_RATE

    return {
        "total": main_ni + upper_ni,
        "main": main_ni,
        "upper": upper_ni,
    }


# ============================================================
# 5. SELF-EMPLOYED CLASS 4 NI
# ============================================================

def calculate_self_employed_ni(profit):
    profit = max(0, profit)

    main_band = min(
        max(0, profit - SE_CLASS4_LOWER_LIMIT),
        SE_CLASS4_UPPER_LIMIT - SE_CLASS4_LOWER_LIMIT,
    )

    upper_band = max(
        0,
        profit - SE_CLASS4_UPPER_LIMIT
    )

    main_ni = main_band * SE_CLASS4_MAIN_RATE
    upper_ni = upper_band * SE_CLASS4_UPPER_RATE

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
    monthly_expenses
):
    annual_turnover = monthly_turnover * 12
    annual_expenses = monthly_expenses * 12

    annual_profit = max(
        0,
        annual_turnover - annual_expenses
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
# 8. CHILD BENEFIT
# ============================================================

def calculate_child_benefit(adjusted_net_income):
    if adjusted_net_income <= CHILD_BENEFIT_HIC_START:
        charge = 0.0

    elif adjusted_net_income >= CHILD_BENEFIT_HIC_FULL:
        charge = CHILD_BENEFIT_ANNUAL

    else:
        excess = adjusted_net_income - CHILD_BENEFIT_HIC_START

        charge = (
            CHILD_BENEFIT_ANNUAL
            * (excess / 20_000)
        )

    net_annual = CHILD_BENEFIT_ANNUAL - charge

    return {
        "gross_annual": CHILD_BENEFIT_ANNUAL,
        "charge": charge,
        "net_annual": net_annual,
        "net_monthly": net_annual / 12,
    }


# ============================================================
# 9. CMS / CHILD MAINTENANCE
# ============================================================

def calculate_cms(
    father_gross_annual,
    shared_care_nights=0
):
    weekly_income = min(
        max(0, father_gross_annual) / 52,
        3_000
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

    # Shared-care reduction.
    #
    # For the flat rate, 52+ nights results in a nil liability.
    if rate == "Flat rate":
        if shared_care_nights >= 52:
            weekly_cms = 0.0

    elif rate in (
        "Reduced rate",
        "Basic rate",
        "Basic Plus",
    ):
        if 52 <= shared_care_nights <= 103:
            weekly_cms *= 6 / 7

        elif 104 <= shared_care_nights <= 155:
            weekly_cms *= 5 / 7

        elif 156 <= shared_care_nights <= 174:
            weekly_cms *= 4 / 7

        elif shared_care_nights >= 175:
            weekly_cms = max(
                0,
                weekly_cms * 0.5 - 7
            )

    monthly_cms = weekly_cms * 52 / 12

    # This £400 figure is explicitly a modelling assumption.
    support = max(
        MINIMUM_SUPPORT,
        monthly_cms
    )

    return {
        "weekly_income": weekly_income,
        "weekly_cms": weekly_cms,
        "monthly_cms": monthly_cms,
        "support": support,
        "rate": rate,
    }


# ============================================================
# 10. LHA
# ============================================================

def get_lha(bedrooms):
    if bedrooms == 1:
        return LHA_1_BED

    return LHA_2_BED


# ============================================================
# 11. UC CAPITAL TARIFF
# ============================================================

def calculate_capital_tariff(savings):
    savings = max(0, savings)

    if savings <= UC_CAPITAL_DISREGARD:
        return 0.0

    if savings > UC_CAPITAL_LIMIT:
        return None

    excess = savings - UC_CAPITAL_DISREGARD

    units = np.ceil(
        excess / 250
    )

    return units * UC_TARIFF_RATE


# ============================================================
# 12. UNIVERSAL CREDIT
#
# No MIF is used here.
# ============================================================

def calculate_uc(
    net_earnings,
    rent,
    bedrooms,
    savings,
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
        }

    lha = get_lha(bedrooms)

    housing_element = min(
        rent,
        lha
    )

    maximum_uc = (
        UC_STANDARD_ALLOWANCE
        + UC_CHILD_ELEMENT
        + housing_element
    )

    work_allowance = (
        UC_WORK_ALLOWANCE_HOUSING
        if housing_element > 0
        else UC_WORK_ALLOWANCE_NO_HOUSING
    )

    earnings_above_allowance = max(
        0,
        net_earnings - work_allowance
    )

    earnings_deduction = (
        earnings_above_allowance
        * UC_TAPER
    )

    uc_before_cap = max(
        0,
        maximum_uc
        - earnings_deduction
        - capital_tariff
    )

    return {
        "eligible": True,
        "maximum_uc": maximum_uc,
        "housing_element": housing_element,
        "work_allowance": work_allowance,
        "earnings_used": net_earnings,
        "earnings_deduction": earnings_deduction,
        "capital_tariff": capital_tariff,
        "uc_before_cap": uc_before_cap,
    }


# ============================================================
# 13. HOUSEHOLD CALCULATION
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
):
    # --------------------------------------------------------
    # Her earned income
    # --------------------------------------------------------

    if employment_type == "employed":

        work = calculate_employed_income(
            mother_income
        )

        net_work_income = work["monthly_net"]

        # UC earnings are based on earned income,
        # not on the separate genuinely-disregarded cash input.
        uc_earnings = work["monthly_net"]

    else:

        work = calculate_self_employed_income(
            mother_income,
            business_expenses,
        )

        net_work_income = work["monthly_net"]

        # No MIF is applied.
        uc_earnings = work["monthly_net"]

    # --------------------------------------------------------
    # CMS
    # --------------------------------------------------------

    cms = calculate_cms(
        father_gross_annual=father_income,
        shared_care_nights=shared_care_nights,
    )

    support = cms["support"]

    # --------------------------------------------------------
    # Universal Credit
    # --------------------------------------------------------

    uc = calculate_uc(
        net_earnings=uc_earnings,
        rent=rent,
        bedrooms=bedrooms,
        savings=savings,
    )

    # --------------------------------------------------------
    # Child Benefit
    #
    # For the model, the income input is used as the ANI proxy.
    # This is explicitly described in the information section.
    # --------------------------------------------------------

    if employment_type == "employed":
        cb_income = work["annual_gross"]
    else:
        cb_income = work["annual_profit"]

    child_benefit = calculate_child_benefit(
        cb_income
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
            0,
            benefits_before_cap
            - BENEFIT_CAP_GREATER_LONDON
        )

    else:
        benefit_cap_reduction = 0.0

    actual_uc = max(
        0,
        uc["uc_before_cap"]
        - benefit_cap_reduction
    )

    total_benefits = (
        actual_uc
        + child_benefit_monthly
    )

    # --------------------------------------------------------
    # IMPORTANT:
    # Other genuinely UC-disregarded cash:
    #
    # - DOES form part of her available household income.
    # - IS NOT taxed.
    # - IS NOT included in UC earnings.
    # - IS NOT included in the Benefit Cap earnings test.
    # --------------------------------------------------------

    total_income = (
        net_work_income
        + other_disregarded_cash
        + total_benefits
        + support
    )

    # --------------------------------------------------------
    # Housing
    # --------------------------------------------------------

    lha = get_lha(
        bedrooms
    )

    rent_above_lha = max(
        0,
        rent - lha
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

        "net_work_income": net_work_income,
        "uc_earnings": uc_earnings,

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

        "other_disregarded_cash": other_disregarded_cash,

        "household_costs": household_costs,
        "total_outgoings": total_outgoings,

        "total_income": total_income,
        "disposable": disposable,
    }


# ============================================================
# UI
# ============================================================

st.title(
    "Single Parent Financial Model"
)

st.caption(
    "2026/27 Greater London — post-birth scenario"
)

st.info(
    "This is a planning model, not an official DWP, HMRC or "
    "Child Maintenance Service calculation."
)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.header("Scenario")

    bedrooms = st.radio(
        "Property size being modelled",
        [1, 2],
        index=1,
        format_func=lambda x: f"{x} bedroom",
    )

    employment_type = st.radio(
        "Work status",
        ["Employed", "Self-employed"],
        horizontal=True,
    )

    st.header("Her circumstances")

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

        # These are retained as descriptive inputs for the
        # self-employment scenario but DO NOT activate an MIF.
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
            "This is additional household cash which is assumed "
            "to be genuinely disregarded for UC and not taxable. "
            "It is nevertheless included in money available to "
            "the household."
        ),
    )

    st.header("His circumstances")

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

    st.header("Housing")

    rent = st.slider(
        "Monthly rent",
        min_value=500,
        max_value=3500,
        value=1500,
        step=25,
    )

    st.header("Monthly household costs")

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
# MAIN CALCULATION
# ============================================================

result = calculate_household(
    mother_income=mother_income,
    employment_type=(
        employment_type
        .lower()
        .replace("-", "_")
    ),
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
    money(result["net_work_income"]),
    help=(
        "Per month after Income Tax and applicable "
        "National Insurance."
    ),
)

cols[1].metric(
    "Total benefits",
    money(result["total_benefits"]),
    help=(
        "Universal Credit after any Benefit Cap "
        "reduction plus Child Benefit."
    ),
)

cols[2].metric(
    "CMS / support",
    money(result["support"]),
)

cols[3].metric(
    "Money left",
    money(result["disposable"]),
)


cols2 = st.columns(4)

cols2[0].metric(
    "Universal Credit",
    money(result["actual_uc"])
)

cols2[1].metric(
    "Child Benefit",
    money(result["child_benefit_monthly"])
)

cols2[2].metric(
    "Monthly rent",
    money(rent)
)

cols2[3].metric(
    "Monthly household costs",
    money(result["household_costs"])
)


# ============================================================
# WORK INCOME
# ============================================================

with st.expander(
    "Income tax & National Insurance",
    expanded=False
):

    work = result["work"]

    if employment_type == "Employed":

        annual_net = (
            work["annual_gross"]
            - work["annual_tax"]
            - work["annual_ni"]
        )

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

        st.write(
            f"Annual net: "
            f"**{money(annual_net)}**"
        )

    else:

        annual_net = (
            work["annual_profit"]
            - work["annual_tax"]
            - work["annual_ni"]
        )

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
    money(result["actual_uc"])
)

benefit_cols[1].metric(
    "Child Benefit",
    money(result["child_benefit_monthly"])
)

benefit_cols[2].metric(
    "TOTAL BENEFITS",
    money(result["total_benefits"])
)


# ============================================================
# UNIVERSAL CREDIT
# ============================================================

with st.expander(
    "Universal Credit",
    expanded=False
):

    uc = result["uc"]

    st.write(
        f"Standard allowance: "
        f"**{money(UC_STANDARD_ALLOWANCE)}**"
    )

    st.write(
        f"Child element: "
        f"**{money(UC_CHILD_ELEMENT)}**"
    )

    st.write(
        f"Housing element: "
        f"**{money(uc['housing_element'])}**"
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
        f"**-{money(uc['capital_tariff'])}**"
    )

    if not uc["eligible"]:

        st.error(
            "Savings exceed £16,000, so the model assumes "
            "no Universal Credit."
        )

    else:

        st.write(
            f"UC before Benefit Cap: "
            f"**{money(uc['uc_before_cap'])}**"
        )

    st.caption(
        "The separate 'Other genuinely UC-disregarded cash' "
        "input is not included in UC earnings."
    )


# ============================================================
# BENEFIT CAP
# ============================================================

with st.expander(
    "Benefit Cap",
    expanded=False
):

    if result["cap_exempt"]:

        st.success(
            "The £881 net-earnings test is reached, so "
            "the model does not apply the Benefit Cap."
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
        f"**{money(BENEFIT_CAP_GREATER_LONDON)} / month**"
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
        "Other genuinely UC-disregarded cash is not used "
        "for the Benefit Cap earnings test."
    )


# ============================================================
# HOUSING / LHA
# ============================================================

with st.expander(
    "Housing & LHA",
    expanded=True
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

    st.warning(
        """
**LHA bedroom entitlement — important disclaimer**

The 1-bedroom / 2-bedroom selector represents the
**size of property being rented**.

For this post-birth scenario, a single mother with one baby
will generally have a **2-bedroom LHA bedroom entitlement**:
one bedroom for herself and one for the child, subject to
the detailed statutory rules.

The 1-bedroom option is therefore a comparison scenario
showing the financial effect of renting a one-bedroom property.

The monetary LHA rate depends on the relevant Broad Rental
Market Area (BRMA), so the Central London figures used here
are scenario assumptions and should ultimately be checked
against the property's postcode.
"""
    )


# ============================================================
# CMS
# ============================================================

with st.expander(
    "Child Maintenance / support",
    expanded=False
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

    st.caption(
        "CMS is modelled indicatively. Actual CMS calculations "
        "can take account of additional circumstances and "
        "adjustments not represented here."
    )


# ============================================================
# SELF-EMPLOYMENT
#
# NO MIF CALCULATION HERE.
# ============================================================

if employment_type == "Self-employed":

    with st.expander(
        "Self-employment",
        expanded=False
    ):

        st.info(
            "The model does not apply a Minimum Income Floor. "
            "Actual self-employed income is used in the model."
        )

        st.write(
            f"Monthly turnover input: "
            f"**{money(mother_income)}**"
        )

        st.write(
            f"Monthly business expenses: "
            f"**{money(business_expenses)}**"
        )

        st.write(
            f"Monthly profit: "
            f"**{money(work['monthly_profit'])}**"
        )

        if startup_period:

            st.write(
                "Self-employed start-up period selected: "
                "**Yes**"
            )

        else:

            st.write(
                "Self-employed start-up period selected: "
                "**No**"
            )

        if gainfully_self_employed:

            st.write(
                "Gainfully self-employed selected: "
                "**Yes**"
            )

        else:

            st.write(
                "Gainfully self-employed selected: "
                "**No**"
            )

        st.caption(
            "These self-employment status inputs are retained "
            "for scenario information only. They do not activate "
            "a Minimum Income Floor in this model."
        )


# ============================================================
# HOUSEHOLD COSTS
# ============================================================

with st.expander(
    "Monthly household costs",
    expanded=False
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
        f"Other UC-disregarded cash: "
        f"**+{money(other_disregarded_cash)} income**"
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

st.caption(
    "The selected-scenario line uses your current selected "
    "income, savings, household costs and UC-disregarded cash. "
    "The comparison lines hold UC-disregarded cash at £0."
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
    180
)

fig, ax = plt.subplots(
    figsize=(11, 5.5)
)


# ------------------------------------------------------------
# Fixed comparison lines
#
# Other-disregarded cash is deliberately £0 for these lines.
# ------------------------------------------------------------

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
            business_expenses=business_expenses,
            startup_period=startup_period,
            gainfully_self_employed=gainfully_self_employed,
            rent=rent_test,
            bedrooms=bedrooms,
            savings=savings,

            # IMPORTANT:
            # Comparison lines deliberately use £0.
            other_disregarded_cash=0,

            father_income=father_income,
            shared_care_nights=shared_care_nights,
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
        linewidth=1.8,
        label=(
            f"Her income input "
            f"£{earnings:,.0f}"
        ),
    )


# ------------------------------------------------------------
# Selected scenario line
#
# This line DOES include the selected
# Other genuinely UC-disregarded cash.
# ------------------------------------------------------------

selected_disposable_values = []

for rent_test in rents:

    selected_result = calculate_household(
        mother_income=mother_income,
        employment_type=(
            employment_type
            .lower()
            .replace("-", "_")
        ),
        business_expenses=business_expenses,
        startup_period=startup_period,
        gainfully_self_employed=gainfully_self_employed,
        rent=rent_test,
        bedrooms=bedrooms,
        savings=savings,

        # IMPORTANT:
        # Selected scenario uses the actual selected amount.
        other_disregarded_cash=other_disregarded_cash,

        father_income=father_income,
        shared_care_nights=shared_care_nights,
        council_tax=council_tax,
        utilities=utilities,
        food=food,
        baby_costs=baby_costs,
        transport=transport,
    )

    selected_disposable_values.append(
        selected_result["disposable"]
    )


ax.plot(
    rents,
    selected_disposable_values,
    linewidth=3,
    linestyle="-",
    label=(
        "Selected scenario "
        f"(income £{mother_income:,.0f}, "
        f"other cash £{other_disregarded_cash:,.0f})"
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
    linewidth=1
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
    use_container_width=True
)


# ============================================================
# INFORMATION
# ============================================================

st.subheader(
    "Information & assumptions"
)

with st.expander(
    "Rules and assumptions",
    expanded=False
):

    st.markdown(
        f"""
### Model scope

This model is **post-birth only**.

There is no pregnancy / before-birth scenario and no age
selector for either the mother or child.

The model assumes a single mother responsible for one child.

---

### Income Tax — 2026/27

- Personal Allowance: **£12,570**
- Basic rate: **20%**
- Basic-rate band: **£37,700**
- Higher-rate threshold: **£50,270**
- Higher rate: **40%**
- Additional-rate threshold: **£125,140**
- Additional rate: **45%**

The model applies the standard Income Tax calculation to
employment income or self-employed profit.

---

### Employee National Insurance

The model uses:

- **8%** between £12,570 and £50,270
- **2%** above £50,270

---

### Self-employed National Insurance

The model uses Class 4 National Insurance:

- **6%** between £12,570 and £50,270
- **2%** above £50,270

The model does not separately calculate Class 2 NI.

---

### Universal Credit

The model uses:

- Single claimant standard allowance: **£{UC_STANDARD_ALLOWANCE:,.2f}/month**
- Child element: **£{UC_CHILD_ELEMENT:,.2f}/month**
- Work allowance with housing costs:
  **£{UC_WORK_ALLOWANCE_HOUSING:,.0f}/month**
- Work allowance without housing costs:
  **£{UC_WORK_ALLOWANCE_NO_HOUSING:,.0f}/month**
- Earnings taper: **55%**

Because this is a post-birth scenario, the claimant is treated
as responsible for the child and therefore receives the relevant
work allowance.

---

### UC savings / capital

The model uses:

- **£6,000 or less:** no capital tariff
- **Above £6,000 to £16,000:** £4.35 per £250 or part thereof
- **Above £16,000:** model assumes no Universal Credit

---

### Benefit Cap — Greater London

The model uses:

- Greater London cap for a lone parent with a child:
  **£{BENEFIT_CAP_GREATER_LONDON:,.2f}/month**
- Earnings exemption threshold used by this model:
  **£{BENEFIT_CAP_EARNINGS_THRESHOLD:,.0f}/month**

The model applies the cap to the benefits before the cap,
with the reduction taken from Universal Credit.

Child Benefit is included in the benefits counted towards
the cap.

---

### Child Benefit

The model uses:

- **£{CHILD_BENEFIT_WEEKLY:.2f}/week**
- **£{CHILD_BENEFIT_ANNUAL:,.2f}/year**

This is the 2026/27 rate for an eldest or only child.

The model uses her employment gross income or self-employed
profit as a simplified proxy for Adjusted Net Income when
calculating the High Income Child Benefit Charge.

In reality, Adjusted Net Income can differ from gross salary
or self-employed profit because of factors such as pension
contributions and other taxable income/reliefs.

---

### Housing / LHA

The model currently uses the following scenario rates:

- 1 bedroom:
  **£{LHA_1_BED_WEEKLY:.2f}/week**
  ≈ **£{LHA_1_BED:,.0f}/month**
- 2 bedrooms:
  **£{LHA_2_BED_WEEKLY:.2f}/week**
  ≈ **£{LHA_2_BED:,.0f}/month**

For a single mother with one baby, the model assumes the
2-bedroom LHA category is the generally applicable
post-birth bedroom entitlement.

The actual LHA rate depends on the relevant BRMA and postcode.

---

### Childcare and Universal Credit

Universal Credit can reimburse up to **85% of eligible
registered childcare costs** where the claimant meets the
eligibility requirements.

For 2026/27, the maximum UC childcare amounts are:

- **One child: £{UC_CHILDCARE_MAX_1_CHILD:,.2f}/month**
- **Two or more children: £{UC_CHILDCARE_MAX_2_PLUS:,.2f}/month**

This app does **not currently include childcare as an input
or add a childcare element to the UC calculation**.

It is included here for information only.

---

### Minimum Income Floor — information only

**The Minimum Income Floor is NOT implemented in this model.**

It does not affect any calculation in this app.

In general, the MIF can become relevant where a UC claimant is
treated as **gainfully self-employed** and would otherwise be
subject to **all work-related requirements**.

For a responsible carer, the child's age can therefore matter
to whether the claimant falls into the relevant work-related
requirements category.

Broadly:

- **Child under 1:** no work-related requirements.
- **Child aged 1:** work-focused interview requirements.
- **Child aged 2:** work-focused interview / work-preparation
  requirements.
- **From age 3:** the responsible carer can be subject to
  all work-related requirements, subject to the claimant's
  individual circumstances.

Where a claimant is gainfully self-employed and subject to
all work-related requirements, the MIF can therefore become
relevant.

However, this app deliberately does **not** calculate or apply
a MIF. The self-employed calculations here use actual
self-employed income only.

A start-up period can also affect whether the MIF applies.

---

### Other genuinely UC-disregarded cash

The amount entered here is treated as:

- **additional household income**
- **not taxable**
- **not UC earnings**
- **not included in the UC earnings taper**
- **not used for the Benefit Cap earnings exemption test**

It nevertheless increases the household's actual money
available each month.

The graph therefore behaves differently for this input:

- comparison lines use **£0** of this cash;
- the **Selected scenario** line uses the amount currently
  selected in the sidebar.

---

### Child Maintenance / CMS

CMS is modelled indicatively from the father's gross annual
income and shared-care nights.

The model does not attempt to reproduce every possible CMS
adjustment, such as all pension, other-child and special
circumstance adjustments.

The **£{MINIMUM_SUPPORT:,.0f}/month** minimum support figure is
a modelling assumption in this app, not a statutory universal
CMS minimum.

---

### Important limitations

This remains a planning model rather than an official benefits
calculator.

Actual entitlement can depend on:

- the UC assessment period;
- exact earnings received in that period;
- pension contributions;
- self-employment accounting;
- exact BRMA/postcode;
- household circumstances;
- benefit-cap exemptions;
- CMS-specific adjustments;
- council tax support;
- childcare arrangements;
- and information held by DWP/HMRC.
"""
    )
