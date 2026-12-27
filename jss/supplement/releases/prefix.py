"""Exact boundary example for picking a different pool start."""
from fractions import Fraction as Q
from math import factorial
def first(f,threshold,alpha):
    for n in range(f+1,129):
        ratio=Q(factorial(2*f)*factorial(2*n-2*f),4**n*factorial(f)*factorial(n-f)*factorial(n))
        if Q(f,n)<threshold and threshold**f*(1-threshold)**(n-f) < alpha*ratio:
            return n
    raise ArithmeticError
def bill(x):return 16*((x+15)//16)
if __name__=='__main__':
    local=[first(f,Q(1,4),Q(1,80)) for f in (1,0)]
    pooled=[first(f,Q(3,20),Q(1,40)) for f in (1,0)]
    assert (local,pooled)==([35,23],[58,38])
    earliest=[]
    for prior,n in enumerate(pooled):
        p=bill(n)
        earliest.append(prior+p+max(0,local[0]-p//2-prior)+max(0,local[1]-p//2))
    assert earliest==[67,59] and list(map(bill,earliest))==[80,64]
    print('Prefix boundary example. Calls and charged calls',earliest,list(map(bill,earliest)))
