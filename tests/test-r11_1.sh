#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
cat > "$t/test.cpp" <<'CPP'
#include "sounds.hpp"
#include <cassert>
#include <numeric>
int main(){
 for(int kind=0;kind<6;kind++){
    auto a=rlsound::tone(kind,100),mute=rlsound::tone(kind,0),half=rlsound::tone(kind,50);
    assert(!a.empty()&&a.size()<=rlsound::rate/2);
    int peak=0;
    for(size_t i=0;i<a.size();i++){
      peak=std::max(peak,std::abs(int(a[i])));
      assert(mute[i]==0);
      assert(std::abs(int(a[i])-2*int(half[i]))<=1);
    }
    assert(peak>100&&peak<5000);
    assert(std::abs(int(a.front()))<10&&std::abs(int(a.back()))<10);
 }
}
CPP
${CXX:-g++} -std=c++17 -I src "$t/test.cpp" -o "$t/test"
"$t/test"
echo 'OK: seis sons originais, envelopes, volume, silêncio e amplitude limitada.'
