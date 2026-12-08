# Exploratory (post hoc, not preregistered)

`adapt_burnin.csv` — `scripts/explore_adapt_burnin.py`: ADAPT and CDIR with 8, 16 or 32 unlabelled development
episodes on the first 6 eval deployments (N = 32, base-tuned thresholds). Scored episodes differ between rows with
different development lengths (episode ids follow the development episodes), so compare ADAPT and CDIR within the
same development length only. Purpose: check whether ADAPT's CF/X deficit is a discovery-speed (experience) limit.
Result: with 16–32 episodes ADAPT's macro recall approaches CDIR's (0.70 vs 0.71; 0.69 vs 0.70) while it still uses
about 1.8–1.9× CDIR's operating transmissions and more development-phase traffic.
