# E34 · Literal spelling and confidence

We encoded 2,048 distinct out-of-inventory strings as reversible bipolar points.<br>
All intact points decoded correctly. At 2,048 dimensions we recovered 2,004 strings from linked wires given the correct shape.<br>
Keep the code experimental and measure trained prediction separately before changing the active inventory.

[ByteCode](literal.py) maps each byte at each position to one of 256 deterministic
random bipolar vectors. The 16 blocks carry length, up to 13 UTF-8 bytes, deterministic
padding and CRC-16. An axis permutation distributes the blocks. Decoding uses 16
small dot-product searches, a length check, a checksum and strict UTF-8. Strings
that exceed capacity raise an error. The checksum can miss errors. Similar strings
can share components, unlike the current SHA-seeded atoms.

[Recovery](recovery.json) uses existing SOP Lang readings from the public evaluation
cache. No task labels are used. The first 2,048 distinct eligible values were taken
in file order, excluding 103 longer ones. They were absent from the final inventory,
which does not imply absence from every past input. The address includes type, arity,
ordered keys and target position. No target spelling or other slot values are provided
to the decoder. Subtracting the shape projects the linked point away from the known
sum of structural tags before unbinding. The probe concerns one wire, even at 8,192
components. A complete reply bundles more signals.

| Components | Direct unbinding | Subtract shape | Cosine 0.8 | Cosine 0.6 | Sampled angles |
|---:|---:|---:|---:|---:|---:|
| 2,048 | 1,254 | 2,004 | 1,233 | 225 | 1,112 |
| 4,096 | 1,926 | 2,046 | 1,908 | 1,012 | 1,480 |
| 8,192 | 2,046 | 2,048 | 2,046 | 1,832 | 1,709 |

Noise columns use shape subtraction and isotropic orthogonal perturbations.
The last column replays wire cosines from a teacher-forced pointVSA checkpoint.
Real errors can be structured and the model has never learned this byte code.
The 2,048 random inputs per dimension gave no accepted text.

[Angle measurement](angles.json) uses the original 24,576-value pointVSA E28 wave 22
and the first four turns of 256 calibration and 256 separate SODA dialogues. Past
turns and current field addresses are given. For every string we test the best
cosine against all available candidates. The lowest 0.005 grid cutoff reaching 90%
calibration precision was 0.36. On test it accepted 759 of 7,142 fields and 686 were
exact (90.38% precision, 10.63% coverage). This threshold measures agreement with
a reference string. It cannot evaluate the plausibility of an alternative answer.
Do not apply it as a global generation rule.

Run with the external E25, E28, E29 and E33 caches present.

```sh
export PYTHONPATH=. CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python experiments/e34_reversible/angles.py
python experiments/e34_reversible/probe.py
```
