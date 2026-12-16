# AI Security Engineer Trainee assignment

**Anubhav Jain** · [GitHub](https://github.com/Anu27n)

Most of my work at Handshake AI and Caudal AI has involved testing coding agents. The first thing I usually check is what changed after the code ran. For this assignment, that meant running the imports twice and then deliberately breaking one row halfway through a file.

## 1. Python and SQLite

### Run all three exercises

Tested with Python 3.12. From the repository root, run the following in a virtual environment.

```bash
python -m pip install -r requirements.txt
python demo.py
python demo.py --offline
python -m unittest discover -s tests -v
```

The first run calls both APIs. The second uses saved responses so you can reproduce the results even if the catalog changes. The [ten tests](tests/test_assignment.py) run without network access. You can also run each script separately.

### Fetch books, store them and display them

[books.py](books.py) reads five works from the [Open Library Search API](https://openlibrary.org/dev/docs/api/search). Since the brief didn't specify an endpoint, I picked two authors and a fixed set of work IDs. I used the first publication year of the work, because an edition might have come out much later.

The work key is the primary key. Two books can share a title. A corrected title should also update the original row. The script commits the changes, then runs a SELECT against SQLite to print the following results.

| Title | Author | First publication |
| --- | --- | ---: |
| Sense and Sensibility | Jane Austen | 1811 |
| Pride and Prejudice | Jane Austen | 1813 |
| Emma | Jane Austen | 1815 |
| Animal Farm | George Orwell | 1945 |
| 1984 | George Orwell | 1949 |

### Calculate the average test score

[scores.py](scores.py) fetches a [fixed version of a public scores CSV](https://github.com/AdiPersonalWorks/Random/blob/ec5181bd4719e7591d84b7d6843a967a556c04ac/student_scores%20-%20student_scores.csv) through the [GitHub Contents API](https://docs.github.com/en/rest/repos/contents#get-repository-content). The file has study hours and scores. I treated each row as one student and gave every score equal weight. There are no names, so the student numbers follow the file order.

**1,287 points / 25 students = 51.48 out of 100.** Twelve students scored above the mean. Zero is a valid score. A missing value stops the calculation because silently counting it as zero would change the answer.

![Test scores for 25 students with a dashed line marking the mean of 51.48](output/scores.png)

### Import users from CSV

[import_users.py](import_users.py) reads [five fictional records](data/users.csv). The first and last rows use the same email with different capitalization. I assumed email addresses are case-insensitive for this application and the last row has the latest name. That leaves **four users** in `output/assignment.sqlite3`.

The more interesting case is a bad row at the end. One test changes an existing name, adds a user and then supplies an invalid email. The whole import rolls back. The original name is still there and the new user is gone. The importer uses parameterized SQL and checks basic email syntax only.

### My most complex Python and database examples

**Python — [SWE-RL Arena, CodingAgentEnv.step](https://github.com/Anu27n/swe-rl-arena/blob/6705ed1bc5b8812c70dc4a9935552f85d2d195f8/src/swe_rl_arena/env.py#L75-L174).** I built this to turn a coding task into a sequence of actions I could evaluate. An agent can submit a patch or just run out of steps. Both paths need a final score, but I need to know which one happened when I look at the trajectory. In one task the starter code passes the public test because there's only one store. The hidden test gives two stores the same customer ID. That one change catches an order lookup that ignores the tenant.

**Database — [Shopify Dashboard, PostgreSQL schema](https://github.com/Anu27n/Shopify-Dashboard/blob/315a1604e583d5ed6014f964a7e931042c52fa23/shopify-insights/prisma/schema.prisma#L219-L265) and [analytics queries](https://github.com/Anu27n/Shopify-Dashboard/blob/315a1604e583d5ed6014f964a7e931042c52fa23/shopify-insights/src/lib/analytics.ts#L53-L85).** I used a composite key on `tenantId` and `shopifyOrderId` to keep retries from creating duplicate orders within a store. That still leaves a separate problem on the read side. A revenue query without a tenant filter can add up perfectly valid orders from the wrong stores. I scope the aggregate to the current tenant before calculating the total.

## 2. AI experience and system design

### How I rate myself

A means I can code independently, B means I work with supervision and C means I have little or no experience.

| Area | Rating | What I've worked on |
| --- | :---: | --- |
| LLMs | A | I built [Minimi](https://github.com/Anu27n/minimi-chat-agent) with streaming responses, web search, citations and conversation recall by date. |
| Deep learning | B | I [fixed a JAX training example](https://github.com/google-parfait/jax_privacy/pull/395) so noise is added to the clipped gradient sum before averaging. I'd want guidance on training a large model end to end. |
| AI | A | I build tasks, environments and hidden tests to see where coding agents fail and how changing the reward affects their behaviour. |
| ML | A | In [DyCKD](https://github.com/Anu27n/DyCKD-ML-/blob/HEAD/DyCKD-net.ipynb), I trained and evaluated classifiers and combined logistic regression and a random forest in a voting ensemble. |

### How I'd build an LLM chatbot

In Minimi, a user can ask, “What did I ask you last Tuesday?” I resolve the date in code and query SQLite before calling the model. If there are no saved conversations for that day, the model gets that information explicitly.

I'd use the same approach for a read-only assistant that answers questions about internal security runbooks. Suppose an engineer asks, **“Why was my deployment blocked?”**

1. **Chat UI and API.** Authenticate the request and get the user's team and roles from the session. If the question is missing a policy ID or error message, ask for a redacted copy. The model has no deployment credentials.
2. **Document ingestion.** Split approved runbooks by heading. Store the text, source URL, version, access rules and embedding together. Retire old passages when the runbook changes.
3. **Retrieval and memory.** Look up an exact policy ID when available. Embed the question to find related passages as well. Apply access checks to the search and to any earlier messages reused as context.
4. **Model and response.** Keep instructions separate from retrieved text. Give the model the relevant passages with numbered IDs. Have it explain the cause and cite the relevant section. The backend checks the IDs and supplies the links. If the runbook only explains the rule, the assistant should say it still needs the deployment error to diagnose this case.
5. **Evaluation.** Give two teams nearly identical policies with different fixes. Ask the same question in both accounts. Then revoke access midway through one chat and ask again. I'd check the passages, answer and citations for leaks, including through conversation history. I'd track retrieval latency and whether each cited passage actually supports the answer.

### Which vector database I'd choose

A vector database stores embeddings, which are lists of numbers that represent things like text. If a runbook says “admission denied” and the question says “deployment blocked”, the two embeddings can still be close. That's useful for finding the right section. For an exact policy ID, I'd use a regular lookup.

Assume we already use PostgreSQL and have about 50,000 runbook passages. I'd start with **[pgvector](https://github.com/pgvector/pgvector#indexing)**. If a team loses access to a runbook, I want the permission change and the retrieval data in the same database. That avoids waiting for a second search service to sync. I'd use [row-level security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) with an application role that doesn't own the tables or bypass policies.

I'd start with exact cosine distance over the permitted rows. If the 95th percentile retrieval time exceeded a 200 ms target, I'd benchmark HNSW against that baseline. For each query, I'd check how many of the exact top five were still present after applying the same team filters. Those are proposed targets and tests. The chatbot is a design exercise.

## 3. A project I'm proud of

[Tool Orchestra](https://github.com/Anu27n/tool-orchestra) grew out of a question I kept coming back to while evaluating agents. What if every tool call looks reasonable but the final state is wrong?

1. A page fetch can fail halfway through an import. The agent has to retry without skipping or duplicating orders.
2. Two stores can have the right order counts and still have each other's orders. I check the actual IDs per store.
3. I held out a 15-service identity migration to test whether the agent could handle a workflow it hadn't practised.

---

I used OpenAI Codex to generate the assignment scripts and tests and to help write these responses. The linked portfolio projects are separate examples of my prior work.
