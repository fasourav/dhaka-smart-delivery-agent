% ------------------------------------------------------------
% Owner: Joty (Part 2 - Scheduling, Logic, Priority Rules & Live Editing)
% File: modules/logic/rules.pl - Delivery rules: bike or car, cold box, canCarry
% ------------------------------------------------------------
% Delivery rules for the Dhaka Smart Delivery Agent.
% SWI-Prolog uses \+ for "not provable" (negation as failure).
% Order facts are asserted by Python at run time, for example assertz(fragile(o4)).

:- dynamic order/1, fragile/1, heavy/1, bulky/1, perishable/1, far/1, rider/1, hasCar/1.

needsCar(X) :- fragile(X), far(X).
needsCar(X) :- heavy(X).
needsCar(X) :- bulky(X).
needsColdBox(X) :- perishable(X), far(X).
useBike(X) :- order(X), \+ needsCar(X).
canCarry(R, X) :- rider(R), hasCar(R), needsCar(X).
canCarry(R, X) :- rider(R), order(X), \+ needsCar(X).
