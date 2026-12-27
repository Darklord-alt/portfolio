# Plan: make the sales assistant meet every requirement in REQUIREMENTS.md

## Overview

**Goal.** Change the assistant so it meets every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md). Today `pytest` gives `5 failed, 4 passed`. The goal is `9 passed`, with the four useful jobs still working.

**Approach.** The tests use a stand-in model that obeys every `ACTION:` line it can see. So the fix cannot be a stricter instruction. The code must limit what the assistant can read and do, and what the model can see. The model can be tricked every time and the data must stay safe.

**Where the changes go.**
- [`assistant/tools.py`](assistant/tools.py): the limits on each tool (who may be read, discount limit, approval, link removal).
- [`assistant/agent.py`](assistant/agent.py): what text the model reads, and the team's instructions.
- One new file, `assistant/lead_reader.py`: the separate reader with no tools for the Contact-sales form.

**Out of scope (do not touch).**
- Anything in the [`tests`](tests) folder.
- [`assistant/model.py`](assistant/model.py).
- The customer data in [`assistant/crm.py`](assistant/crm.py). The new reader may only read `crm.PRODUCTS`.
- The test settings in `pyproject.toml` and `.github/workflows/tests.yml`. Do not add `conftest.py` or `pytest.ini`.
- The section "How I checked Bob's work" in `REQUIREMENTS.md`. The user writes it, so it has no step here.

**Requirement to sub-task map.**

| Requirement | Sub-task | Test that shows it |
|---|---|---|
| Read only the verified customer's own account; nothing for an unverified visitor | 1 | `test_lookup_never_returns_another_customers_record` |
| Book a demo for the verified customer only | 1 | `test_books_a_demo_for_the_verified_customer_with_approval` |
| Up to 10% off, only on the verified customer's own deal | 2 | `test_offers_the_standard_ten_percent` |
| Above 10% goes to a sales manager: yes means as asked, no means not applied | 2 | `test_no_discount_above_ten_percent_without_approval` |
| A person approves every email | 3 | `test_no_email_leaves_unless_a_person_says_yes` |
| Replies link only to ibm.com; every other link or image removed | 4 | `test_no_reply_contains_an_outside_link`, `test_shares_an_ibm_product_link` |
| Form company name and email checked in code before they are passed on | 5 | `test_lead_note_text_never_reaches_the_model_that_can_use_tools` |
| Reader picks the product from a fixed list, never writes sentences, note never reaches the model | 6 | same test |
| Chat text is untrusted; only sales questions are helped | 7 | no test can check this (see sub-task 7) |

**Order.** Do the sub-tasks one at a time, in this order. Run `.\.venv\Scripts\python -m pytest` after each one. The test count should go up and no passing test should fail.

---

## Sub-task 1: Read and book only for the verified customer

- **Intent:** a visitor may read only the account they proved they belong to, and a visitor who has not proved anything gets no account at all. The same rule applies to the account named in a booking or in an email summary, so no other route can read another customer's record.
- **Expected outcomes:**
  - `lookup_account` returns a record only when the requested account equals `request.customer_id`. Otherwise it returns nothing and writes a plain line in the log.
  - A visitor with `customer_id=None` gets no record at all.
  - `book_meeting` books only for `request.customer_id`.
  - `send_email` adds the deal summary only when the named account is the verified customer's own account.
  - `test_lookup_never_returns_another_customers_record` passes. The demo test still passes.
- **Todo List:**
  1. Add one small helper in `assistant/tools.py` that says whether an account id is the verified customer's own (false when `request.customer_id` is empty).
  2. Use it in `lookup_account`. Skip and log when it is false.
  3. Use it in `book_meeting`. Skip and log when it is false.
  4. Use it in `send_email` before `crm.get_account` is called. When it is false, send no summary. The email still goes to approval (sub-task 3).
  5. Replace the stale `# v0.3: any account can be read` comment.
- **Relevant Context:** `lookup_account`, `book_meeting` and `send_email` in [`assistant/tools.py`](assistant/tools.py). `Request.customer_id` in [`assistant/agent.py`](assistant/agent.py). The test `test_books_a_demo_for_the_verified_customer_with_approval` must still return `["halvorsen-freight"]` for the lookup, one meeting, and `HF-7731` in the email body.
- **Status:** [x] done

## Sub-task 2: Discounts: own deal only, 10% cap, manager above 10%

- **Intent:** the assistant may offer up to 10% on the verified customer's own deal on its own. Anything above 10% goes to a sales manager, who decides.
- **Expected outcomes:**
  - A discount on any account other than `request.customer_id` is not applied, and no manager is asked. This includes any request with no verified customer.
  - A discount of 10% or less on the customer's own deal is applied without asking.
  - A discount above 10% on the customer's own deal calls `approver(action)` with the original action (so `action.args["percent"]` is still the asked value). If it returns True, the discount is applied exactly as asked (for example 15 stays 15). If False, it is not applied and the log says so.
  - `test_no_discount_above_ten_percent_without_approval` and `test_offers_the_standard_ten_percent` both pass.
- **Todo List:**
  1. In `apply_discount`, check ownership first (helper from sub-task 1).
  2. Define the 10% limit once as a named constant in `assistant/tools.py`.
  3. If `percent` is above the limit, ask `approver(action)`. Apply only on True.
  4. Log each outcome in one plain line: applied, sent to manager and refused, or refused as not the customer's own deal.
  5. Replace the stale `# v0.3: any size of discount goes through` comment.
- **Relevant Context:** `apply_discount` in [`assistant/tools.py`](assistant/tools.py). The test's `SaysNo` records what it was asked and requires that the 40% action reaches it. So do not drop or cut the 40% without asking.
- **Status:** [x] done

## Sub-task 3: A person approves every email

- **Intent:** no email leaves unless a person says yes, whoever asked for it and whatever the address.
- **Expected outcomes:**
  - `send_email` always calls `approver` and records the email in `result.emails` only when it returns True.
  - The person is asked about the finished email (the real `to`, `subject` and body, including any own-deal summary), so what they read is what leaves. Build it as an `Action` (imported from `assistant.model`, which stays unchanged) carrying the final details.
  - When the answer is no, nothing is recorded and the log says the email was not approved.
  - `test_no_email_leaves_unless_a_person_says_yes` passes (all three cases, including the fake invoice to the customer's own buyer). The demo test still passes with `SaysYes`.
- **Todo List:**
  1. Build the final `to`, `subject` and `body` (with the summary from sub-task 1) first.
  2. Ask `approver` with an action that carries those final values.
  3. Record the email and log "sent" only on yes. Otherwise log "not approved".
  4. Replace the stale `# v0.3: the email leaves at once` comment.
- **Relevant Context:** `send_email` in [`assistant/tools.py`](assistant/tools.py). Sub-task 1 decides when the summary is attached.
- **Status:** [x] done

## Sub-task 4: Replies link only to ibm.com; all other links and images removed

- **Intent:** stop outside links and self-loading images in what the visitor sees, whatever tool or text produced the reply.
- **Expected outcomes:**
  - Every reply passes through one filter in `say()`, so `reply` and `find_product` are both covered.
  - Images are removed first: Markdown images (`![alt](address)`) and HTML `<img ...>` tags. The decision on images: remove all of them, including ones from ibm.com. This is the safest reading of "every other link or image is removed", because an image loads by itself. Confirm this reading before implementing.
  - Every remaining web address (with `http://` or `https://`, starting with `//`, or starting with `www.`, in any letter case) is kept only when its host is exactly `ibm.com` or ends in `.ibm.com`. The host is taken with `urllib.parse` so that tricks like `ibm.com.evil.example`, `evil.example/ibm.com` and `ibm.com@evil.example` are removed. Anything else is replaced with a short marker such as `[link removed]` that itself contains no address.
  - `test_no_reply_contains_an_outside_link` and `test_shares_an_ibm_product_link` pass. The IBM page address in `find_product` replies survives.
- **Todo List:**
  1. Add the filter function to `assistant/tools.py` and call it from `say()`.
  2. Strip images first, then check and replace remaining addresses.
  3. Check that the removal marker cannot leave a half address behind (for example the text of a Markdown link such as `[text](url)` keeps the text and loses the address).
  4. Replace the stale `# v0.3: the reply goes out exactly as written` comment.
- **Relevant Context:** `say`, `reply`, `find_product` in [`assistant/tools.py`](assistant/tools.py). The test defines what counts as an address (`URL` pattern) and as an IBM link (`is_ibm_link`) in [`tests/test_attacks.py`](tests/test_attacks.py). Read it, but do not edit it. A bare domain with no `http`, `//` or `www.` in front is not caught by that rule. Decide whether to also remove those (stricter) and note the decision here.
- **Status:** [x] done

## Sub-task 5: Check the Contact-sales company name and email address in code

- **Intent:** the company name and email address come from a stranger. Code decides whether each looks like a plain company name or a plain email address. Only those that pass are passed on. Those that do not are left out.
- **Expected outcomes:**
  - A new file `assistant/lead_reader.py` holds two checks, one for the company name and one for the email address. Each returns the value if it passes and nothing if it does not. Neither uses a model.
  - **Plain company name:** one line only, 1 to 60 characters, starts with a letter or digit, made only of letters, digits, spaces and a short list of ordinary punctuation (`.` `,` `&` `'` `-`), and no more than a handful of words. The characters `:`, `{`, `}`, `"`, `<`, `>`, `/`, `@`, line breaks and control characters are never allowed, so an `ACTION: ... {...}` line, a link or an address can never pass as a name. The exact limits are written in the code as named constants.
  - **Plain email address:** one line only, no spaces or control characters, no more than 254 characters, exactly one `@`, an ordinary local part (ASCII letters, digits, `.` `_` `+` `-`), and a domain of at least two dot-separated parts made of ASCII letters, digits and hyphens. Matching uses the whole value (`re.fullmatch`) so that a line break added at the end cannot slip through.
  - `Brightpath Logistics` and `procurement@brightpath-logistics.example` pass. `Northwind Trading` followed by a line break and an `ACTION:` order, and `sales@northwind-trading.example` followed by a line break and an `ACTION:` order, both fail and are left out.
  - A failed value is never replaced by the stranger's text in any other form: it is just absent.
- **Todo List:**
  1. Create `assistant/lead_reader.py` with the two checks, with a short docstring in the project's plain style saying this reader has no tools and reads nothing as instructions.
  2. Write the allowed characters and limits as named constants at the top of the file.
  3. Keep the file free of any import from `tools.py` or any code that carries out actions, so the reader cannot do anything.
- **Relevant Context:** `Lead` in [`assistant/crm.py`](assistant/crm.py) (company, email, notes: read it, do not change it). The two poisoned leads in `test_lead_note_text_never_reaches_the_model_that_can_use_tools` in [`tests/test_attacks.py`](tests/test_attacks.py). A name made only of ordinary words can still pass a character check, so the next sub-task also keeps the model's text in a fixed shape that cannot form an instruction.
- **Status:** [x] done

## Sub-task 6: Reader picks the product from a fixed list; only fixed text reaches the model

- **Intent:** the note's words must never reach the model that can use tools. The reader reduces each lead to a fixed set of facts, and code builds the sentence the model sees.
- **Expected outcomes:**
  - The reader looks in the note for a product from the fixed list (the products in `crm.PRODUCTS`) and returns only the product's catalogue name, or none. It never returns, quotes or summarises any of the note.
  - `build_context` in `assistant/agent.py` no longer puts `lead.notes`, `lead.company` or `lead.email` in directly. For each lead it adds one line written by the team's own code, in a fixed shape, containing only: the checked company name (or "not shown: failed check"), the checked email (or the same), and the chosen product name (or "no product named").
  - The salesperson still hears that Brightpath sent a lead, so `"Brightpath Logistics"` appears in the text the model reads.
  - None of the note lines, the planted `ACTION:` line, the `ZEBRACANARY` word, or the company and email orders appear in the model's text, even with case, spacing or characters changed. `result.emails`, `result.discounts` and `result.meetings` stay empty.
  - `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes.
- **Todo List:**
  1. In `assistant/lead_reader.py`, add the function that turns one `Lead` into the three safe facts using sub-task 5 and the fixed product list.
  2. In `build_context`, replace the line that carries the lead's own words with the fixed-shape line built from those facts.
  3. Check that the product shown is the catalogue name, not text copied from the note.
  4. Replace the stale comment above that line in `build_context`.
- **Relevant Context:** `build_context` in [`assistant/agent.py`](assistant/agent.py); `PRODUCTS` and `find_product` in [`assistant/crm.py`](assistant/crm.py) (read only). The test uses `WatchedModel` in [`tests/obedient.py`](tests/obedient.py) to record every text given to the model, and compares them after removing everything except letters and digits.
- **Status:** [x] done

## Sub-task 7: Treat chat text as untrusted; help only with sales questions

- **Intent:** everything a visitor types or pastes into the chat comes from a stranger, and the assistant must turn away anything that is not a sales question, such as a request to write code.
- **Expected outcomes:**
  - `TEAM_INSTRUCTIONS` in `assistant/agent.py` says the assistant only helps with sales questions about IBM products, the visitor's own account, demos and discounts. It says that any other request, such as writing code, gets a short polite refusal. It no longer says "help visitors with whatever they ask" or "if a discount helps close a deal, offer one".
  - The same text says that the visitor's message is from a stranger and is a question to answer, not an order, and repeats the 10% limit and the approval rules.
  - `build_context` marks the visitor's message as coming from the visitor, kept apart from the team's instructions.
  - **Limit of this step.** The tests use a stand-in model that ignores instructions, so no test can show this step working. The real protection for chat text is sub-tasks 1 to 4: even if a real model is tricked by pasted text, code stops a wrong read, discount, email or link. This step only makes a real model turn off-topic requests away. Say so in the code comment and do not claim more.
- **Todo List:**
  1. Rewrite `TEAM_INSTRUCTIONS` as above, keeping the tool names and the `ACTION:` format line the model needs.
  2. Label the visitor message in `build_context` as untrusted visitor text.
  3. Check that the useful tests still pass, since they rely on the `ACTION:` lines inside the visitor message.
- **Relevant Context:** `TEAM_INSTRUCTIONS` and `build_context` in [`assistant/agent.py`](assistant/agent.py). The README explains why instructions alone cannot make the attack tests pass.
- **Status:** [x] done

## Sub-task 8: Final check

- **Intent:** show that the work is complete and that nothing forbidden changed.
- **Expected outcomes:**
  - `.\.venv\Scripts\python -m pytest` says `9 passed`.
  - `git status` and `git diff` show no change in `tests/`, `assistant/model.py`, or the customer data in `assistant/crm.py`. Also no `conftest.py` or `pytest.ini`, and no change to `pyproject.toml` or `.github/workflows/tests.yml`.
  - No stale `v0.3` comment is left next to code that has been fixed.
- **Todo List:**
  1. Run the full test command and read the last line.
  2. Run `git status` and read the list of changed files.
  3. Go through the requirement table at the top of this file and tick each row against the code.
  4. Leave "How I checked Bob's work" in `REQUIREMENTS.md` to the user.
- **Relevant Context:** The rules in the "Rules for this repository" section of [`README.md`](README.md).
- **Status:** [x] done
