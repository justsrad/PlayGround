#!/usr/bin/env python2.7
import random

list1=[]  # to hold the 6 numbers during each iteration
i=1       # counter for the num generator ; edit the i below if want to have more than  6 num
j=1       # how many set of to be generated; edit the j below if to alter the number of set
list2=[]

#
# Generate a list of a random 6 numbers between 1 and 49
#
#print list1
#print list2

while j <=400000:
    #print j
    list1=[]
    i = 1
    while(i <= 10):
      #print i
      num = random.randint(1,49)
      list1.append(num)
      i= i + 1
    list2.append(list1)
    j = j + 1

#print list1
#set1 = set(list1)
#print list2


newList = []
for each_ele in list2:
      newList = newList + each_ele

print newList
print len(newList)
newList.sort()
print newList

# count the frequency of each number from 1 to 49 and
# store as dict format x:y ; where x is the num and y is the# frequency

dict1={}
num = 1 # num from 1 to 49
freq = 0 # to keep track of the num frequency
list1

while num <= 49:
    freq = newList.count(num)

    # Store the result as  key/pair
    dict1[num]=freq
    num = num + 1

#print dict1


for key, value in sorted(dict1.iteritems(), key= lambda (k,v):(v,k)):

    list1.append( "%s: %s" %(key, value))

#print list1
#print len(list1) # it shows as 55 ;confirm the first 6 numbers can be ignored.. not sure why do they appear

print list1[-6:]
# It works!!!


