#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/wait.h>
#include <sys/resource.h>
#include <time.h>
#include <fcntl.h>

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    int arg_start = 1;
    // Optional: --evict <path> to drop page cache for a file via POSIX_FADV_DONTNEED
    while (arg_start + 1 < argc && argv[arg_start][0] == '-' && argv[arg_start][1] == '-' && argv[arg_start][2] == 'e') {
        int fd = open(argv[arg_start + 1], O_RDONLY);
        if (fd >= 0) {
            posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED);
            close(fd);
        }
        arg_start += 2;
    }
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    pid_t pid = fork();
    if (pid == 0) {
        int dn = open("/dev/null", O_WRONLY);
        if (dn >= 0) { dup2(dn, 1); dup2(dn, 2); close(dn); }
        execv(argv[arg_start], &argv[arg_start]);
        _exit(127);
    }
    int status = 0;
    struct rusage ru;
    wait4(pid, &status, 0, &ru);
    clock_gettime(CLOCK_MONOTONIC, &t1);
    double ms = (t1.tv_sec - t0.tv_sec) * 1000.0 + (t1.tv_nsec - t0.tv_nsec) / 1e6;
    int rc = WIFEXITED(status) ? WEXITSTATUS(status) : 128;
    printf("%.3f %ld %d\n", ms, ru.ru_maxrss, rc);
    return 0;
}
