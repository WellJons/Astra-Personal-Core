# Boundaries and roadmap

Windows is the execution endpoint, Astra Desktop is the subscription-backed intelligence. Mac is a future storage/server endpoint, not a model host. No data or credentials in Git.

The local tool registry accepts exact IDs, not generated shell. Task state and audit changes share a transaction; a crash while running is not a reason to run again. Tools are currently read-only. No scheduler is installed.

Bridge compatibility is based on the existing Edward client protocol; live validation is required. Fixed synthetic prompts only. Do not mix with real game or private contexts. The current Astra provider has no demonstrated isolation. Do not treat successful heartbeat as proof of model readiness or privacy.

Next milestones: dedicated SDK tools and health tests, preference retrieval and editing, authenticated Mac file/memory API, explicit authorization for mutations, recovery UI, skill staging and review. Use a separate trusted VM for untrusted generated code. No auto-install or permission escalation.
