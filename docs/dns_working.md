# DNS working

The MVP uses dnslib to parse/build DNS messages and forwards misses to a configured upstream resolver. This is forwarding resolution: a recursive upstream does the recursion. Iterative recursion means the resolver follows referrals from root to TLD to authoritative servers; use Unbound for that in deployment. UDP demo only; TCP production support remains required.
