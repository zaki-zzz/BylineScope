'use strict';
const target = [8,2,9,6,12,11,1,7,4,3,5,10];

function solve(index,selected) {
  const positions=target.filter(x=>selected.has(x));
  return records[index].rows.find(([,order])=> {
    let at=0;
    for(const x of order) if(selected.has(x)&&x!==positions[at++]) return false;
    return true;
  });
}
