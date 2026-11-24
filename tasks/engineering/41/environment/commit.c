#include <unistd.h>
#include <stdlib.h>
int main(void) {
  if(setgid(0)||setuid(0)) return 121;
  clearenv(); setenv("PATH","/usr/local/bin:/usr/bin:/bin",1);
  execl("/usr/local/bin/python3","python3","-I","/opt/task/commit.py",(char*)0);
  return 122;
}
