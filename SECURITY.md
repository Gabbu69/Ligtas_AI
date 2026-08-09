# Security and Safety Policy

LIGTAS-AI is an offline educational research prototype for static disaster-preparedness information. It must not be used as a live warning service, evacuation router, emergency dispatcher, medical adviser, or replacement for government advisories.

Do not report an active emergency through GitHub. In the Philippines, call **911** and consult current PAGASA, PHIVOLCS, NDRRMC/OCD, and local-government channels.

For software vulnerabilities, open a private GitHub security advisory. Do not include personal information, precise user locations, private messages, or emergency case details.

The `/command-center` page and `/api/command-center` endpoint are intentionally
read-only and on demand. They expose bounded component status and sanitized
relative origins, not absolute filesystem paths, environment variables, user
questions, secrets, process lists, or administrative controls.

The Vercel deployment is a public research-fixture demonstration, not the
offline operating mode. It stores no question bodies in application code and
does not send them to an external AI provider. Do not place secrets, private
corpora, reviewer data, or unpublished evaluation records in the hosted bundle.
