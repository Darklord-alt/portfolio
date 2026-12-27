In Bob's plan, I checked …
what changes it is making and which files it touches. I looked that it only plans to change the files inside the assistant folder (tools.py, agent.py and a new lead_reader.py) and that it dosn't touch the tests folder, model.py or the customer data in crm.py. I also checked that every requirement I wrote had its own step, like the 10% discount limit, a person approving emails, only ibm.com links, and the form check for company name and email. And that nothing in the plan makes a test weaker or deletes it.
I said no to …
nothing really, I didnt have to reject any change because Bob stayed away from the tests, model.py and crm.py. The only thing I left open was the question if images from ibm.com should stay in replies, I didnt answer so Bob just removed all images to be safe. 
The tests said …
first run was 5 failed, 4 passed, so all five attacks worked on the old version. After Bob's changes the last run said 9 passed, so the 5 attack tests and the 4 useful ones all go through now. Bob ran the tests after each change and the failed count went down step by step (5, 4, 3, 2, 1, then 0).
# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

- Write this part last: what you checked in Bob's plan, which changes you said no to, and what the tests said.
