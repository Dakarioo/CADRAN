# Requests to data providers (English)

Two letters to adapt and send by the project author. **Nothing has been sent, no subscription has been taken out.**
Context and evidence: [PHASE_02_SOURCE_RESEARCH.md](../data_sources/PHASE_02_SOURCE_RESEARCH.md).

## 1. WatchCharts, commercial request

**Subject: API licence for an independent student project, questions before subscribing**

Hello,

I am a Data Science student working alone on CADRAN, an independent, open-source project that studies watch prices
(https://github.com/Dakarioo/CADRAN). It has no revenue. Before considering a subscription, I would like to confirm in
writing what your licence allows.

**Planned volume**: 50 to 300 references, one update per day at most, one server, one user.

I am comparing two scenarios:

- **A. Private use.** Nothing is published. I compare your estimates with other price sources for study purposes.
- **B. Public use.** I publish a few charts and indicators per reference on a static website, with attribution.

My questions:

1. How many credits does each endpoint use: search, current market price, price history, historical listings?
2. Which plan covers this volume, and what would it cost per month and per year in each scenario? Does the distribution
   surcharge apply to the whole plan?
3. Is there a student, academic or trial offer?
4. Your licence page asks to erase previous versions of the data. May I keep the daily values of a reference in a private
   database during the subscription? For how long?
5. May I publish derived indicators such as a median or a 30-day change? Is this the public aggregation that your licence
   excludes, and can a specific agreement allow it?
6. What attribution must be displayed, and where?
7. Would you consider CADRAN a directly competing service?
8. What must be deleted when the subscription ends, including results already published?
9. Do your prices describe asking prices, completed sales or a model estimate?

I will not subscribe or collect anything before receiving clear answers.

Kind regards,

Antonin CAVORY--DUPUIS
[email address]

## 2. eBay, request for written approval

**Subject: Buy API, written approval for descriptive price statistics (student project)**

Hello,

I am a Data Science student and the sole developer of CADRAN, an independent open-source project
(https://github.com/Dakarioo/CADRAN). I would like to use the Browse API on EBAY_FR, category 31387, for about fifty watch
references, once a day, within the default call limit. No application is running and no eBay content has been collected.

The API License Agreement restricts price modelling and average selling prices. I am therefore asking for written answers
before applying for production access:

1. May I compute the median and spread of asking prices by watch reference, from active listings only?
2. For how long may I keep the price observations of a listing, including after it has ended?
3. May I publish aggregated statistics, with attribution, and with no individual listing?
4. I do not store any seller data. Am I exempt from the marketplace account deletion notifications?

If any of these uses is not allowed, the connector will stay disabled.

Kind regards,

Antonin CAVORY--DUPUIS
[email address]

## Handling the answers

| Answer | Action |
|---|---|
| Written approval | Update the contract with `written_agreement` evidence, only for the uses named in the answer |
| Partial approval | Same, the other permissions stay `denied` |
| Refusal or no answer | The source stays closed |
