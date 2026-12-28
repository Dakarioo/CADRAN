# Partnership request to a dealer (English)

Template to adapt and send by the project author. **Nothing has been sent.** Replace the brackets and remove what does not
apply. French version: [PARTNERSHIP_REQUEST_FR.md](PARTNERSHIP_REQUEST_FR.md).

## Message

**Subject: permission to analyse your watch listings for a student project**

Hello,

My name is Antonin CAVORY--DUPUIS and I am a Data Science student. I am the sole developer of CADRAN, an independent data
analysis project about the watch market. Its source code is public: https://github.com/Dakarioo/CADRAN.

I would like to study real pre-owned prices without extracting information from any website without permission. I am
therefore asking whether you would agree to share an export of your watch listings, once or at regular intervals.

**Useful fields**: listing identifier, title, brand, reference number, asking price, currency, condition, listing date
and, if possible, whether the listing was withdrawn or sold. A CSV or JSON file is enough. I do not need any information
about your customers, margins or suppliers, nor your photographs.

**What I would do with it, if you agree:**

| Use | Details | Your choice |
|---|---|---|
| Storage | Private database, accessible only to me | Yes / No |
| History | Keep the successive prices of a listing for [365] days | Yes / No / Other period |
| Analysis | Median and spread by reference, from at least 5 listings | Yes / No |
| Publication of aggregates | Statistics with no identifiable listing, with or without your name | Yes / No |
| Publication of a listing or an individual price | Not planned | No, unless you ask for it |
| Passing the file on to a third party | Excluded | No |

You could withdraw your permission at any time. Your data would then be erased, backups included.

This is a study project, so I cannot promise payment, visibility or any commercial benefit. I can share with you the
analyses carried out on your own listings.

If you are open to the idea, a written reply stating which uses you accept is enough to start. A small sample would let
us check the format before any decision. I am happy to answer questions.

Kind regards,

Antonin CAVORY--DUPUIS
[email address] | [phone number, optional]

## Before sending

- Check the address on the dealer's website and mention a specific page or service.
- Say in one sentence why this dealer was chosen.
- Record the date and channel in [PARTNER_PROSPECTS.md](../data_sources/PARTNER_PROSPECTS.md).

## After an agreement

Keep the written reply outside the repository, create the contract `data/contracts/partner-<name>.json` with the accepted
uses only, then drop the export in `data/inbox/`. A point left unanswered stays `unknown`, which means refused.
