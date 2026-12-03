# CFROI, explained from zero

## The three statements, only what we need
- **Income statement** (a year of activity): Revenue, then EBIT (operating profit before interest and tax), then Net income. Depreciation is a non-cash cost inside it.
- **Balance sheet** (a snapshot on the last day of the year): Assets = Liabilities + Equity. Always. If it doesn't balance, the data is wrong.
- **Cash flow statement**: where the cash actually went.

Words we use:
- **Gross PPE**: property, plant and equipment at what it originally cost.
- **Accumulated depreciation**: how much of that cost has been written off so far.
- **Net PPE** = Gross PPE minus accumulated depreciation.
- **Goodwill / intangibles**: what was paid for acquisitions above the book value of what was bought.

## Why not ROE or ROCE?
ROE = Net income / Book equity. Two problems:
1. **Old plant looks very profitable.** A 20-year-old plant is almost fully depreciated, so book assets are tiny and ROE is huge, even if the business is ordinary.
2. **Depreciation and leverage choices** move accounting profit without changing cash.

CFROI fixes both: it uses **gross** plant (before depreciation) and **cash** flow (before depreciation), and turns them into an **IRR**, which can be compared across companies, sectors and countries.

## The idea
Pretend the whole company is **one project**:
- Today you pay **GI** (gross investment): everything invested in the business.
- Each year for **n** years it pays you **GCF** (gross cash flow).
- At the end the plant is worn out, but you get back **NDA** (non-depreciating assets: cash, receivables, inventory, land), which do not wear out.

CFROI is the interest rate at which that deal breaks even:

```
GI = GCF/(1+r) + GCF/(1+r)^2 + ... + GCF/(1+r)^n + NDA/(1+r)^n
```

Picture it as a cash flow timeline:

```
year:   0        1      2     ...     n
       -GI     +GCF   +GCF    ...   +GCF + NDA
```

Two cases to build intuition (both are unit tests):
- GI = 100, GCF = 10, NDA = 100: you pay 100, earn 10 a year, get 100 back. That is a bond at par: **r = 10%**, whatever n is.
- GI = 100, GCF = 57.62, n = 2, NDA = 0: an annuity. **r = 10%**.

## The four inputs
| Input | Formula here | Meaning |
|---|---|---|
| Gross plant | Gross PPE | Cost of the depreciating assets |
| NDA | Total assets - Net PPE - Goodwill - (Current liabilities - Current debt) | Assets that don't wear out, net of free financing from suppliers (payables) |
| GI | Gross plant + NDA | All capital invested |
| GCF | EBIT x (1 - tax) + Depreciation | Cash the operations throw off each year, before financing |
| n (life) | Gross PPE / Depreciation | How many years until the plant needs replacing |

Why subtract non-debt current liabilities? Payables are money suppliers lend you for free. That capital isn't provided by shareholders or lenders, so it isn't part of the investment.

Why add back depreciation? It is not a cash payment. The plant was paid for when it was bought, and that payment is already in GI.

Why EBIT and not net income? EBIT is before interest, so CFROI measures the business, not how it is financed. Debt and equity holders together own the GCF.

## TCS FY2026, worked by hand (INR million)
- EBIT 667,140; tax 24.6%; depreciation 55,600
- Gross PPE 532,760; Net PPE 251,000; Goodwill 94,630
- Total assets 1,823,720; current liabilities 609,140; current debt 0

1. GCF = 667,140 x (1 - 0.246) + 55,600 = **558,624**
2. NDA = 1,823,720 - 251,000 - 94,630 - 609,140 = **868,950**
3. GI = 532,760 + 868,950 = **1,401,710**
4. Life = 532,760 / 55,600 = 9.58, rounded to **10 years**
5. Excel: `=RATE(10, 558624, -1401710, 868950)` gives **39.3%**

NTPC FY2026 for contrast: huge gross plant (power plants), 26-year life, thin cash flow per rupee of plant, so about **6.5%**. Software needs few physical assets, power plants need many.

## From CFROI to value: EV / GI
- EV (enterprise value) = market cap + debt + minority interest - cash: what you'd pay for the whole business.
- EV / GI = how many rupees the market pays per rupee invested.
- If CFROI equals the cost of capital, EV/GI should be about 1 (NTPC, Tata Steel are close to 1).
- If CFROI is far above it, the market pays a premium (HUL about 25x, TCS about 6x).
- In our data the rank correlation between CFROI and EV/GI is **0.84**.

HOLT's full valuation goes further: it **fades** each firm's CFROI toward the average over time (high returns attract competition) and discounts the resulting cash flows. Saying this in the interview shows you know where the simple version stops.

## Real vs nominal (know this)
HOLT restates gross plant in **today's money** (old plant bought when prices were lower would otherwise look too cheap) and reports a **real** CFROI, net of inflation. This project uses historical cost, so its CFROI is **nominal**. With Indian inflation at 4 to 6%, a nominal 10% is roughly a real 4 to 6%.
