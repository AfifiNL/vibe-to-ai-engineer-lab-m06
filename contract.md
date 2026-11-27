# What the helpdesk needs from every answer

Our helpdesk program files each answer automatically. It can only read an answer that is a JSON object, nothing else,
with exactly these fields:

| Field | Type | Meaning |
|---|---|---|
| answer | text | the reply the customer reads |
| category | one of: orders, shipping, returns, warranty, products, other | where the helpdesk files it |
| needs_human | true or false | true when a colleague must reply, for example when the documents do not answer the question |
| sources | list of document file names | the shop documents the answer is based on (empty when there are none) |
