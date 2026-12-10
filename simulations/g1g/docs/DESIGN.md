# G1G design notes

## System boundary and perspectives
Inside: the computing system's processing and storage, its actuator and sensor ports on the borrowed structure, the
encoding/decoding and calibration it performs, and the impairment it causes to the structure's primary function.
Outside but counted: another processor used for offloading (its operations and storage), the communication link.
*Marginal* perspective: the structure already exists for its own purpose; its construction is sunk. *Total* perspective:
the structure's elements (line stages, ladder elements) are charged like held values, shared over its users. An
internally constructed copy (INT_ANALOG) always pays for its elements.

## Ledgers (per output sample unless one-off)
internal ops; internal storage; actuation (driven samples) and drive power; observation (sensor samples); impairment
of the primary function; calibration (samples driven and observed, operations incl. computing the exact target);
ports; constructed elements; communication (offloading: two values per sample); remote ops and storage; added latency;
restoration time (release). Verification (C-2): sparse stored inputs and comparison operations.

## Break-even (delay task)
With prices p_op, p_mem (per value per sample), p_act, p_obs, p_imp, p_port and one-off costs amortized over U samples,
borrowing beats the internal buffer iff
p_mem·(S_int − S_ext) > p_op·(O_ext − O_int) + p_act + p_obs + p_imp·I + [(p_act + p_obs)·N_cal,driven + p_op·O_cal + p_port·2]/U
(+ p_mem·(structure elements)/users under the total perspective), plus verification and fallback costs from C when the
relation drifts or access is intermittent (a warm fallback restores S_int).

## Information access
Methods see the task input, their own drive, the sensor reading, the datasheet model and (during calibration and
verification only) the exact target they compute at a counted cost. A sealed proxy test checks that calibration and use
never read the structure's hidden parameters.
