import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

# ============================================================
# SINGLE PARENT FINANCIAL MODEL
# 2026/27 — GREATER LONDON
# ============================================================

st.set_page_config(
    page_title="Single Parent Financial Model",
    page_icon="£",
    layout="wide",
)

# ============================================================
# 1. RATES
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

LHA_1_BED_WEEKLY = 331.39
LHA_2_BED_WEEKLY = 412.86

LHA_1_BED = LHA_1_BED_WEEKLY * 52 / 12
LHA_2_BED = LHA_2_BED_WEEKLY * 52 / 12

ASSUMED_MINIMUM_SUPPORT = 400.00


# ============================================================
# 2. HELPERS
# ============================================================

def money(value):
    return f"£{value:,.0f}"


def money2(value):
    return f"£{value:,.2f}"


# ============================================================
# 3. INCOME TAX
# ============================================================

def calculate_income_tax(gross):
    gross = max(0.0, gross)

    if gross <= 100_000:
        allowance = PERSONAL_ALLOWANCE
    else:
        allowance_reduction = (gross - 100_000) / 2
        allowance = max(
            0.0,
            PERSONAL_ALLOWANCE - allowance_reduction,
        )

    taxable = max(
        0.0,
        gross - allowance,
    )

    basic_taxable = min(
        taxable,
        BASIC_RATE_BAND,
    )

    basic_tax = (
        basic_taxable * BASIC_RATE
    )

    higher_band_limit = max(
        0.0,
        ADDITIONAL_RATE_THRESHOLD - allowance,
    )

    higher_taxable = max(
        0.0,
        min(
            taxable,
            higher_band_limit,
        ) - BASIC_RATE_BAND,
    )

    higher_tax = (
        higher_taxable * HIGHER_RATE
    )

    additional_taxable = max(
        0.0,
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
    gross = max(0.0, gross)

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
    profit = max(0.0, profit)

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

        # Simplified ANI proxy used for
        # Child Benefit modelling.
        "adjusted_net_income": annual_gross,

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
    annual_turnover = (
        monthly_turnover * 12
    )

    annual_expenses = (
        monthly_expenses * 12
    )

    annual_profit = max(
        0.0,
        annual_turnover
        - annual_expenses,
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

        # Simplified ANI proxy.
        "adjusted_net_income": annual_profit,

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
# 9. CMS
# ============================================================

def calculate_cms(
    father_gross_annual,
    shared_care_nights=0,
):
    weekly_income = min(
        max(
            0.0,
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
            7.0
            + 0.17
            * (weekly_income - 100)
        )

        rate = "Reduced rate"

    elif weekly_income <= 800:

        weekly_cms = (
            weekly_income * 0.12
        )

        rate = "Basic rate"

    else:

        weekly_cms = (
            800 * 0.12
            + (weekly_income - 800) * 0.09
        )

        rate = "Basic Plus"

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

    return {
        "weekly_income": weekly_income,
        "weekly_cms": weekly_cms,
        "monthly_cms": monthly_cms,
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
# 11. CAPITAL TARIFF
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
# 12. UNIVERSAL CREDIT
# ============================================================

def calculate_uc(
    net_earnings,
    rent,
    bedrooms,
    savings,
):

    capital_tariff = (
        calculate_capital_tariff(
            savings
        )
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

    lha = get_lha(
        bedrooms
    )

    housing_element = min(
        rent,
        lha,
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
        0.0,
        net_earnings
        - work_allowance,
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
        "earnings_used": net_earnings,
        "earnings_deduction": earnings_deduction,
        "capital_tariff": capital_tariff,
        "uc_before_cap": uc_before_cap,
    }


# ============================================================
# 13. HOUSEHOLD MODEL
# ============================================================

def calculate_household(
    mother_income,
    employment_type,
    business_expenses,
    rent,
    bedrooms,
    savings,
    other_disregarded_cash,
    father_income,
    shared_care_nights,
    council_tax,
    utilities,
    food,
    child_costs,
    transport,
):

    # --------------------------------------------------------
    # Mother's work income
    # --------------------------------------------------------

    if employment_type == "employed":

        work = calculate_employed_income(
            mother_income
        )

    else:

        work = calculate_self_employed_income(
            mother_income,
            business_expenses,
        )

    net_work_income = (
        work["monthly_net"]
    )

    # --------------------------------------------------------
    # Universal Credit
    #
    # Other genuinely UC-disregarded cash is deliberately
    # NOT included in net earnings here.
    # --------------------------------------------------------

    uc = calculate_uc(
        net_earnings=net_work_income,
        rent=rent,
        bedrooms=bedrooms,
        savings=savings,
    )

    # --------------------------------------------------------
    # CMS
    # --------------------------------------------------------

    cms = calculate_cms(
        father_gross_annual=father_income,
        shared_care_nights=shared_care_nights,
    )

    support = max(
        ASSUMED_MINIMUM_SUPPORT,
        cms["monthly_cms"],
    )

    # --------------------------------------------------------
    # Child Benefit
    # --------------------------------------------------------

    child_benefit = calculate_child_benefit(
        work["adjusted_net_income"]
    )

    child_benefit_monthly = (
        child_benefit["net_monthly"]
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
    # TOTAL HOUSEHOLD INCOME
    #
    # The other-disregarded-cash input:
    #
    # - does NOT get taxed
    # - does NOT count as UC earnings
    # - DOES increase actual cash available
    #
    # Therefore it is included here.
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

    lha = get_lha(
        bedrooms
    )

    rent_above_lha = max(
        0.0,
        rent - lha,
    )

    household_costs = (
        council_tax
        + utilities
        + food
        + child_costs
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
        "uc": uc,
        "cms": cms,
        "support": support,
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
        "disposable": disposable,
    }


# ============================================================
# 14. TITLE
# ============================================================

st.title(
    "Single Parent Financial Model"
)

st.caption(
    "2026/27 Greater London — post-birth scenario"
)

st.info(
    "This model assumes one child has already been born "
    "and the mother is 25+. There is no pregnancy scenario "
    "or age selector."
)


# ============================================================
# 15. SIDEBAR
# ============================================================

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

    else:

        business_expenses = 0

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
            "Cash which genuinely does not count as "
            "UC earnings or taxable income in this model. "
            "It still increases actual household cash."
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

    shared_care_nights = (
        shared_care[1]
    )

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

    child_costs = st.slider(
        "Child costs",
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
# 16. MAIN CALCULATION
# ============================================================

result = calculate_household(
    mother_income=mother_income,
    employment_type=employment_type.lower(),
    business_expenses=business_expenses,
    rent=rent,
    bedrooms=bedrooms,
    savings=savings,
    other_disregarded_cash=other_disregarded_cash,
    father_income=father_income,
    shared_care_nights=shared_care_nights,
    council_tax=council_tax,
    utilities=utilities,
    food=food,
    child_costs=child_costs,
    transport=transport,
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
)

cols[1].metric(
    "Total benefits",
    money(
        result["total_benefits"]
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
# 19. BENEFITS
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
# 20. UNIVERSAL CREDIT DETAIL
# ============================================================

with st.expander(
    "Universal Credit",
    expanded=False,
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
        "Child Benefit counts towards the Benefit Cap. "
        "Where the cap applies, the reduction is taken "
        "from a capped benefit such as Universal Credit."
    )


# ============================================================
# 22. HOUSING / LHA
# ============================================================

with st.expander(
    "Housing & LHA",
    expanded=True,
):

    st.write(
        f"Property being modelled: "
        f"**{bedrooms} bedroom"
        f"{'s' if bedrooms != 1 else ''}**"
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
LHA bedroom entitlement

The 1-bedroom / 2-bedroom selector represents the
property being rented.

For a single mother with one child, a two-bedroom
LHA entitlement will generally apply, subject to
the detailed bedroom-entitlement rules.

The actual monetary LHA rate depends on the relevant
Broad Rental Market Area (BRMA) and postcode.
"""
    )


# ============================================================
# 23. CMS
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
        f"Assumed support floor: "
        f"**{money(ASSUMED_MINIMUM_SUPPORT)} / month**"
    )

    st.write(
        f"Support included in household income: "
        f"**{money(result['support'])} / month**"
    )

    st.caption(
        "The £400 figure is a modelling assumption, "
        "not a statutory CMS minimum."
    )


# ============================================================
# 24. HOUSEHOLD COSTS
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
        f"Child costs: "
        f"**{money(child_costs)}**"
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
# 25. GRAPH
# ============================================================

st.subheader(
    "Disposable income vs rent"
)

st.caption(
    "The fixed lines show different earned-income levels. "
    "The selected scenario line uses all currently selected "
    "inputs, including Other genuinely UC-disregarded cash."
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
#
# These deliberately set other_disregarded_cash = 0.
# ------------------------------------------------------------

for earnings in earnings_levels:

    disposable_values = []

    for rent_test in rents:

        test_result = calculate_household(
            mother_income=earnings,
            employment_type=employment_type.lower(),
            business_expenses=business_expenses,
            rent=rent_test,
            bedrooms=bedrooms,
            savings=savings,
            other_disregarded_cash=0,
            father_income=father_income,
            shared_care_nights=shared_care_nights,
            council_tax=council_tax,
            utilities=utilities,
            food=food,
            child_costs=child_costs,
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


# ------------------------------------------------------------
# SELECTED SCENARIO LINE
#
# IMPORTANT:
# This DOES include the selected
# Other genuinely UC-disregarded cash.
# ------------------------------------------------------------

selected_disposable_values = []

for rent_test in rents:

    selected_result = calculate_household(
        mother_income=mother_income,
        employment_type=employment_type.lower(),
        business_expenses=business_expenses,
        rent=rent_test,
        bedrooms=bedrooms,
        savings=savings,

        # Selected scenario includes this cash.
        other_disregarded_cash=other_disregarded_cash,

        father_income=father_income,
        shared_care_nights=shared_care_nights,
        council_tax=council_tax,
        utilities=utilities,
        food=food,
        child_costs=child_costs,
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
        f"Selected scenario "
        f"(income £{mother_income:,.0f}"
        f" + other cash "
        f"{money(other_disregarded_cash)})"
    ),
)


# ------------------------------------------------------------
# LHA line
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

ax.grid(
    alpha=0.25
)

ax.legend()

st.pyplot(
    fig,
    use_container_width=True,
)


# ============================================================
# 26. INFORMATION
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

It assumes:

- one qualifying child has already been born;
- the mother is 25+;
- the mother is a single claimant;
- there is no pregnancy / pre-birth scenario;
- there is no mother-age selector;
- there is no child-age selector.

### Income Tax — 2026/27

- Personal Allowance: **£12,570**
- Basic rate: **20%**
- Basic-rate band: **£37,700**
- Higher-rate threshold: **£50,270**
- Higher rate: **40%**
- Additional-rate threshold: **£125,140**
- Additional rate: **45%**

### Employee National Insurance

- 8% between £12,570 and £50,270
- 2% above £50,270

### Universal Credit

- Single claimant aged 25+: **£{UC_STANDARD_ALLOWANCE:,.2f}/month**
- One child element: **£{UC_CHILD_ELEMENT:,.2f}/month**
- Work allowance with housing costs: **£{UC_WORK_ALLOWANCE_HOUSING:,.0f}/month**
- Work allowance without housing costs: **£{UC_WORK_ALLOWANCE_NO_HOUSING:,.0f}/month**
- Earnings taper: **55%**

### Universal Credit capital

- £6,000 or less: no capital tariff
- £6,000–£16,000: £4.35 per £250 or part thereof
- Above £16,000: normally no Universal Credit

### Benefit Cap — Greater London

- Single parent with children: **£{BENEFIT_CAP_GREATER_LONDON:,.2f}/month**
- Net earnings test used by this model: **£{BENEFIT_CAP_EARNINGS_THRESHOLD:,.0f}/month**
- Child Benefit counts towards the Benefit Cap.

### Child Benefit

- Only/eldest child: **£{CHILD_BENEFIT_WEEKLY:.2f}/week**
- Annual amount used by the model: **£{CHILD_BENEFIT_ANNUAL:,.2f}**

The Child Benefit charge is modelled using Adjusted Net Income.

This simplified model uses employment gross income or
self-employed profit as the ANI proxy. It does not model
every possible ANI adjustment, such as pension contributions.

### Central London LHA scenario rates

- 1 bedroom: **£{LHA_1_BED_WEEKLY:.2f}/week**
- 1 bedroom: approximately **£{LHA_1_BED:,.0f}/month**
- 2 bedrooms: **£{LHA_2_BED_WEEKLY:.2f}/week**
- 2 bedrooms: approximately **£{LHA_2_BED:,.0f}/month**

The actual monetary LHA rate depends on the applicable
BRMA and postcode.

### LHA bedroom entitlement

The property selector represents the size of property
being modelled.

For a single mother with one child, a two-bedroom LHA
entitlement will generally apply, subject to the detailed
bedroom-entitlement rules.

The actual LHA rate depends on the relevant BRMA and postcode.

### Self-employment and the Minimum Income Floor

The current model deliberately does **not** apply a Minimum
Income Floor (MIF), because it does not ask for the child's age.

The child's age can become relevant to MIF in a
self-employed Universal Credit scenario.

Broadly:

- **Child under 1:** generally no work-related requirements;
  MIF does not apply.
- **Child aged 1:** generally work-focused interview
  requirements; MIF does not normally apply.
- **Child aged 2:** generally work-preparation requirements;
  MIF does not normally apply.
- **Child aged 3 or over:** the responsible carer can become
  subject to all work-related requirements. If she is gainfully
  self-employed and outside the relevant start-up period, the
  MIF can become relevant.

Where MIF applies, Universal Credit may use an assumed level
of earnings based on expected work rather than her actual
lower self-employed profit.

Therefore MIF matters primarily when modelling a low-profit
self-employed claimant once the youngest child is old enough
for the relevant work-related requirements.

This model intentionally leaves MIF out rather than pretending
to know the child's age.

### Child Maintenance

The CMS calculation shown is indicative.

The model also includes an assumed
**£{ASSUMED_MINIMUM_SUPPORT:,.0f}/month** support floor.

This is a modelling assumption and **not a statutory CMS minimum**.

### Other genuinely UC-disregarded cash

This input is treated as cash available to the household.

It therefore:

- increases actual household disposable income;
- is not included in employment/self-employment taxable income;
- is not included in the UC earnings calculation.

The main household calculation includes it.

The **selected scenario graph line also includes it**.

The fixed comparison lines deliberately use £0 for this
separate cash input so that they remain clean comparisons
of earned-income levels.

### Important

This is a planning model, not an official DWP, HMRC or CMS
calculation.

Actual entitlement can depend on assessment periods,
earnings treatment, capital, pension contributions,
childcare, household circumstances, local authority rules
and information held by DWP, HMRC or CMS.
"""
    )
