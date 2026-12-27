# Approval Desk

**The AI sales assistant proposes. A person decides.**

A one-page inbox for a sales manager, built on top of a sales assistant whose weak spots were fixed first. Every email the assistant wants to send, and every discount above 10%, waits in the inbox until a person clicks Approve or Reject. The click decides what really happens.

## Who it is for

- **Sales teams** that want an AI assistant to answer customers and prepare discounts and emails, without letting it spend money or send mail on its own.
- **Compliance and security officers** who must show that a person signed off on anything risky.
- **Sales managers** who want one place to see what the assistant is asking for, and to say yes or no in one click.

## What it is worth to them

- **Money stays under control.** Up to 10% off the assistant may offer on its own, and only on the verified customer's own deal. Anything bigger waits for a manager, who decides, and a "no" really means no discount.
- **Nothing leaves by surprise.** Every email waits for a person to read it first, including the deal summary the assistant adds at the bottom.
- **Safe against tricks.** The assistant was hardened first: a customer can only read their own account, outside links and images are stripped from replies, and Contact-sales form text never reaches the model that can use tools. So a pasted or hidden instruction cannot make the assistant do more than the rules allow.
- **Easy to explain to an auditor.** Each request shows what was asked, who decided, and what the assistant actually did.

## How it works

The page runs the real assistant code from this repository. Each customer request runs in its own thread. When the assistant needs a person, its approver puts the action in the inbox and waits for the manager's click. The assistant code is not changed or copied.

Run it:

```
.\.venv\Scripts\python -m desk.server
```

Then open http://127.0.0.1:8000. The terminal version is `python -m desk.demo_cli`.

## What this first version is, and is not

- It uses the stand-in model from the tests, which obeys any `ACTION:` line, so the examples are written as ACTION lines. A real model plugs in at the same place.
- Everything is kept in memory and on your own computer. There are no logins, no database and no notifications yet.
- It shows the idea working end to end. It is not yet something a company could deploy.

## Next upgrade

Sign-in for managers, a saved record of every decision (who, when, what), and a real model in place of the stand-in.
