"""
student.py  --  CNF Conversion & Propositional Resolution
=========================================================
CS 165A -- Coding Assignment 3: Logical Reasoning

Instructions
------------
* Complete every function / method body marked with
      raise NotImplementedError("TODO")
* Do NOT modify any provided (already-implemented) method signatures.
* You may add private helper functions anywhere below the imports.

Submission
----------
Upload only this file to Gradescope.
"""


from __future__ import annotations
from typing import Optional
from logic import (
    Formula, Atom, Not, And, Or, Implies, Iff,
    Literal, Clause, CNF,
    clause_to_str, cnf_to_str,
)


# ---------------------------------------------------
# CNF Conversion
# ---------------------------------------------------

def eliminate_implications(formula: Formula) -> Formula:
    """
    Step 1 of CNF conversion: eliminate -> and <->.

    Rewrite rules:
      phi -> psi   becomes   NOT(phi) OR psi
      phi <-> psi  becomes   (NOT(phi) OR psi) AND (phi OR NOT(psi))

    Apply recursively to all sub-formulas.

    Args:
        formula: Any propositional formula.

    Returns:
        An equivalent formula using only NOT, AND, OR.

    Examples:
        >>> P, Q = Atom("P"), Atom("Q")
        >>> eliminate_implications(P >> Q)
        (NOT P OR Q)
        >>> eliminate_implications(Iff(P, Q))
        ((NOT P OR Q) AND (P OR NOT Q))
    """
    # TODO: Implement this function.

    if isinstance(formula, Atom):
        return formula

    if isinstance(formula, Not):
        return Not(eliminate_implications(formula.sub))

    if isinstance(formula, And):
        return And(
            eliminate_implications(formula.left),
            eliminate_implications(formula.right)
        )

    if isinstance(formula, Or):
        return Or(
            eliminate_implications(formula.left),
            eliminate_implications(formula.right)
        )

    if isinstance(formula, Implies):
        return Or(
            Not(eliminate_implications(formula.left)),
            eliminate_implications(formula.right)
        )

    if isinstance(formula, Iff):
        left = eliminate_implications(formula.left)
        right = eliminate_implications(formula.right)

        return And(
            Or(Not(left), right),
            Or(left, Not(right))
        )

def move_negation_inward(formula: Formula) -> Formula:
    """
    Step 2 of CNF conversion: push NOT inward using De Morgan's laws
    and eliminate double negations.

    Rewrite rules:
      NOT NOT phi       becomes   phi
      NOT (phi AND psi) becomes   NOT phi OR NOT psi
      NOT (phi OR psi)  becomes   NOT phi AND NOT psi

    Precondition: formula contains no -> or <->
                  (call eliminate_implications first).

    Args:
        formula: A formula with only NOT, AND, OR.

    Returns:
        An equivalent formula in Negation Normal Form (NNF).

    Examples:
        >>> P, Q = Atom("P"), Atom("Q")
        >>> move_negation_inward(Not(And(P, Q)))
        (NOT P OR NOT Q)
        >>> move_negation_inward(Not(Not(P)))
        P
    """
    # TODO: Implement this function.

    if isinstance(formula, Atom):
        return formula

    if isinstance(formula, Not):

        sub = formula.sub

        if isinstance(sub, Not):
            return move_negation_inward(sub.sub)

        if isinstance(sub, And):
            return Or(
                move_negation_inward(Not(sub.left)),
                move_negation_inward(Not(sub.right))
            )

        if isinstance(sub, Or):
            return And(
                move_negation_inward(Not(sub.left)),
                move_negation_inward(Not(sub.right))
            )

        return Not(move_negation_inward(sub))

    if isinstance(formula, And):
        return And(
            move_negation_inward(formula.left),
            move_negation_inward(formula.right)
        )

    if isinstance(formula, Or):
        return Or(
            move_negation_inward(formula.left),
            move_negation_inward(formula.right)
        )


def distribute_or_over_and(formula: Formula) -> Formula:
    """
    Step 3 of CNF conversion: distribute OR over AND.

    Key rewrite rules:
      phi OR (psi AND chi)   becomes   (phi OR psi) AND (phi OR chi)
      (phi AND psi) OR chi   becomes   (phi OR chi) AND (psi OR chi)

    Precondition: formula is in NNF
                  (call move_negation_inward first).

    Args:
        formula: A formula in NNF.

    Returns:
        An equivalent formula in CNF.

    Examples:
        >>> P, Q, R = Atom("P"), Atom("Q"), Atom("R")
        >>> distribute_or_over_and(Or(P, And(Q, R)))
        ((P OR Q) AND (P OR R))
    """
    # TODO: Implement this function.

    if isinstance(formula, Atom) or isinstance(formula, Not):
        return formula

    if isinstance(formula, And):
        return And(
            distribute_or_over_and(formula.left),
            distribute_or_over_and(formula.right)
        )

    if isinstance(formula, Or):

        left = distribute_or_over_and(formula.left)
        right = distribute_or_over_and(formula.right)

        if isinstance(left, And):
            return distribute_or_over_and(
                And(
                    Or(left.left, right),
                    Or(left.right, right)
                )
            )

        if isinstance(right, And):
            return distribute_or_over_and(
                And(
                    Or(left, right.left),
                    Or(left, right.right)
                )
            )

        return Or(left, right)


def formula_to_clauses(cnf_formula: Formula) -> CNF:
    """
    Convert a formula already in CNF form (as a Formula tree) into a
    set of Clause (frozenset of literals).

    This function is provided -- do not modify it.
    It is called after distribute_or_over_and().
    """
    def collect_disjuncts(f: Formula) -> list:
        if isinstance(f, Or):
            return collect_disjuncts(f.left) + collect_disjuncts(f.right)
        elif f.is_literal():
            return [f]
        else:
            raise ValueError(f"Expected a literal or Or, got: {f}")

    def collect_conjuncts(f: Formula) -> list:
        if isinstance(f, And):
            return collect_conjuncts(f.left) + collect_conjuncts(f.right)
        else:
            return [f]

    clauses: CNF = set()
    for conjunct in collect_conjuncts(cnf_formula):
        clause = frozenset(collect_disjuncts(conjunct))
        clauses.add(clause)
    return clauses


def to_cnf(formula: Formula) -> CNF:
    """
    Full CNF pipeline: convert any propositional formula to a set of
    clauses in Conjunctive Normal Form.

    This function is provided -- do not modify it.
    """
    step1 = eliminate_implications(formula)
    step2 = move_negation_inward(step1)
    step3 = distribute_or_over_and(step2)
    return formula_to_clauses(step3)


# ---------------------------------------------------
# Propositional Resolution
# ---------------------------------------------------

def resolve(clause1: Clause, clause2: Clause):
    """
    Apply the propositional resolution rule to two clauses.

    The resolution rule:
      Given clause C1 containing literal L, and
             clause C2 containing literal NOT L,
      the resolvent is (C1 \\ {L}) union (C2 \\ {NOT L}).

    Resolve on the FIRST complementary pair found.
    Return None if no complementary pair exists.

    Args:
        clause1: A frozenset of literals.
        clause2: A frozenset of literals.

    Returns:
        The resolvent clause (frozenset), or None.

    Examples:
        >>> P, Q, R = Atom("P"), Atom("Q"), Atom("R")
        >>> resolve(frozenset([P, Q]), frozenset([Not(P), R]))
        frozenset({Q, R})
        >>> resolve(frozenset([P]), frozenset([Not(P)]))
        frozenset()
        >>> resolve(frozenset([P]), frozenset([Q]))
        None
    """

    for literal in clause1:

        complement = literal.negate()

        if complement in clause2:

            new_clause = (
                (clause1 - {literal}) |
                (clause2 - {complement})
            )

            return frozenset(new_clause)

    return None


def resolution_prover(kb: list, query: Formula) -> bool:
    """
    Use propositional resolution to determine whether kb |= query.

    Algorithm (proof by refutation):
      1. Convert (KB AND NOT query) entirely to CNF clauses.
      2. Repeatedly resolve pairs of clauses; add new resolvents.
      3. Derive the empty clause  -> return True  (query is entailed).
      4. No new clauses can be added -> return False.

    Args:
        kb:    List of propositional Formula objects (the knowledge base).
        query: A propositional Formula to be proved.

    Returns:
        True  if kb |= query, False otherwise.

    Examples:
        >>> P, Q = Atom("P"), Atom("Q")
        >>> resolution_prover([P >> Q, P], Q)
        True
        >>> resolution_prover([P >> Q, P], Not(Q))
        False
    """

    clauses = set()

    for sentence in kb:
        clauses |= to_cnf(sentence)

    clauses |= to_cnf(Not(query))

    new = set()

    while True:

        clause_list = list(clauses)

        for i in range(len(clause_list)):
            for j in range(i + 1, len(clause_list)):

                resolvent = resolve(
                    clause_list[i],
                    clause_list[j]
                )

                if resolvent is not None:
                    if resolvent == frozenset():
                        return True

                    new.add(resolvent)

        if new.issubset(clauses):
            return False

        clauses |= new


# ---------------------------------------------------------------------------
# Main -- smoke-test (modify freely for your own testing)
# Run this script locally for testing after implementing a section.
# Command:
# python3 student.py
# ---------------------------------------------------------------------------

def run_tests():
    P, Q, R, S = Atom("P"), Atom("Q"), Atom("R"), Atom("S")

    print("=" * 60)
    print("TEST SUITE: CNF Conversion & Resolution")
    print("=" * 60)

    passed = 0
    failed = 0

    def check(name, got, expected):
        nonlocal passed, failed
        if got == expected:
            print(f"  [PASS] {name}")
            passed += 1
        else:
            print(f"  [FAIL] {name}")
            print(f"         Expected : {expected}")
            print(f"         Got      : {got}")
            failed += 1

    # --- eliminate_implications ---
    print("\n--- eliminate_implications ---")
    check("P -> Q  becomes  NOT P OR Q",
          eliminate_implications(P >> Q), Or(Not(P), Q))
    check("P <-> Q  becomes  (NOT P OR Q) AND (P OR NOT Q)",
          eliminate_implications(Iff(P, Q)),
          And(Or(Not(P), Q), Or(P, Not(Q))))
    check("Atom P  unchanged",
          eliminate_implications(P), P)
    check("Nested: P -> (Q -> R)",
          eliminate_implications(P >> (Q >> R)),
          Or(Not(P), Or(Not(Q), R)))

    # --- move_negation_inward ---
    print("\n--- move_negation_inward ---")
    check("NOT NOT P  becomes  P",
          move_negation_inward(Not(Not(P))), P)
    check("NOT (P AND Q)  becomes  NOT P OR NOT Q",
          move_negation_inward(Not(And(P, Q))), Or(Not(P), Not(Q)))
    check("NOT (P OR Q)  becomes  NOT P AND NOT Q",
          move_negation_inward(Not(Or(P, Q))), And(Not(P), Not(Q)))
    check("Literal NOT P  unchanged",
          move_negation_inward(Not(P)), Not(P))

    # --- to_cnf (full pipeline) ---
    print("\n--- to_cnf (full pipeline) ---")
    check("P->Q  =  {NOT P, Q}",
          to_cnf(P >> Q), {frozenset([Not(P), Q])})
    check("NOT(P AND Q)  =  {NOT P OR NOT Q}",
          to_cnf(Not(And(P, Q))), {frozenset([Not(P), Not(Q)])})
    check("P OR (Q AND R)  =  {P OR Q}, {P OR R}",
          to_cnf(Or(P, And(Q, R))),
          {frozenset([P, Q]), frozenset([P, R])})
    check("P AND (Q OR NOT R)  =  {P}, {Q OR NOT R}",
          to_cnf(And(P, Or(Q, Not(R)))),
          {frozenset([P]), frozenset([Q, Not(R)])})

    # --- resolve ---
    print("\n--- resolve ---")
    check("Resolve {P,Q} and {NOT P,R}  =  {Q,R}",
          resolve(frozenset([P, Q]), frozenset([Not(P), R])),
          frozenset([Q, R]))
    check("Resolve {P} and {NOT P}  =  {} (empty clause)",
          resolve(frozenset([P]), frozenset([Not(P)])),
          frozenset())
    check("No complement  ->  None",
          resolve(frozenset([P]), frozenset([Q])),
          None)
    check("Resolve {P,Q} and {NOT Q,R}  =  {P,R}",
          resolve(frozenset([P, Q]), frozenset([Not(Q), R])),
          frozenset([P, R]))

    # --- resolution_prover ---
    print("\n--- resolution_prover ---")
    check("Modus Ponens: {P->Q, P} |= Q",
          resolution_prover([P >> Q, P], Q), True)
    check("{P->Q, P} |/= NOT Q",
          resolution_prover([P >> Q, P], Not(Q)), False)
    check("Hypothetical Syllogism: {P->Q, Q->R} |= P->R",
          resolution_prover([P >> Q, Q >> R], P >> R), True)
    check("Disjunctive Syllogism: {P OR Q, NOT P} |= Q",
          resolution_prover([Or(P, Q), Not(P)], Q), True)
    check("Empty KB |/= P",
          resolution_prover([], P), False)
    check("Tautology: |= P OR NOT P",
          resolution_prover([], Or(P, Not(P))), True)
    check("Contradiction: {P, NOT P} |= Q",
          resolution_prover([P, Not(P)], Q), True)
    check("Chain: {P->Q, Q->R, R->S, P} |= S",
          resolution_prover([P >> Q, Q >> R, R >> S, P], S), True)

    print()
    print("=" * 60)
    total = passed + failed
    print(f"Results: {passed}/{total} tests passed")
    print("All tests passed!" if failed == 0 else f"{failed} test(s) failed.")
    print("=" * 60)


if __name__ == "__main__":
    run_tests()