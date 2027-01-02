# Guard and QA implementation plan

1. Write tests with synthetic host documents and native hook input shapes.
2. Implement versioned, bounded, fail-closed CLI guard and read-only diagnostic
   Claude hook; replay adversarial denial cases.
3. Implement quality evidence gate without executing commands; replay all
   required/missing/stale/failed/Sonar cases.
4. Document host trust and opt-in per-client boundaries in EN/ES and examples.
5. Run isolated new tests plus project gate; compare pre-existing failures,
   preserve exact tested change in commits and deliver to integration.
