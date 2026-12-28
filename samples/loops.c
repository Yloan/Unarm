int fib(int n){ if(n<2) return n; return fib(n-1)+fib(n-2);}
int count(const char*s,char c){int n=0; while(*s){ if(*s==c) n++; else if(*s=='!') n+=2; s++;} return n;}
int classify(int x){ switch(x){case 1:return fib(3);case 2:return count("aab",'a');case 7:return 9;default: return x>100? x*2:x;} }
void _start(void){int t=0; for(int i=0;i<10;i++){ t+=classify(i); if(t>50) break;} for(;;);}
