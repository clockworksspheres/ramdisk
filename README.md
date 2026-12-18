# ramdisk

A cross platform python library that provides the same interface to create and manage a ramdisk across operating systems.

This software is covered by the [unlicense](https://unlicense.org)

This software is at version 2

A [clockworksspheres](https://clockworksspheres.github.io/) project.

# Why Cross Platform?

Any project that is cross platform could benefit from a standard interface to access basic functionality the same way across platforms.  This project abstracts operating specific details of creating and maintaining a ramdisk with a single interface that works the same across operating systems.

Runs on Linux, macOS and Windows.

# ramdisk - why?

Interface to use, eventually for cross-platform setup and maintenance of ramdisk, primarily for build pipelines and unittesting, for DevOps purposes.  This interface is the same across platforms, so you don't need to know how ramdisks work on every platform.  One interface, multiple OS platforms.

* faster builds
* get around corrupt build cache problems (cache poisoning)
* testing code requiring a clean, fast disk

This is why the ramdisk code was written for non-windows systems first.

The primary author of the ramdisk code first became a fan of building scientific software where he could in ramdisk where he could on systems with IDE spinning disks.  This is when he became aware of problems where builds were taking just as long, or errors would persist between builds, then becoming aware of build systems having caching type mechanisms, often in completely separate, proprietary parts of the operating system, to keep their secret sauce secret.  Using filesystem watching, or tripwire software, watching for those locations, one could find those locations, and mount a ramdisk at those locations as well, just prior to a build, perform a build, for a clean cache, and once the build was complete, unmount both the disk where the build was done, and the build where the cache was mounted, so next build, there would be no cache to pick up the old build, instead of the new changes, and the new changes would automatically get picked up and built.

Caches are great.  What happens with caching - if part of a cached build is found, that cached part will be used, instead of recompiling that part, and continue the process the compile.  This makes building software much faster.  However, the compile is supposed to check to make sure none of the code that makes up that chunk has changed, significantly. Then there's an argument over what significantly means or not. The person that wants the compiling done may really need that part compiled, while the person that made the build tool may not think that part is meaningful to compile. then we start calling that "cache poisoning".

Then the importance of the prior paragraph makes more sense.  Cache poisoning becomes a big deal, and ramdisks become very important in build chains when specific needs aren't met, especially when building per specific needs in scientific build tool stacks.a build will skip compiling and one will never be able to get the feature one needs in the build tool unless they can figure out how to fix the build tool chain.  Or use a ramdisk, or similar method to get past the cache poisoning problem.

One can recursively remove or erase caches - but they're not in the same location from project to project.

Recursively removing directory structures is very dangerous, if one gets it wrong, parts of the operating system can go missing, personal directories, shared scientific data that is worth millions of dollars, etc, etc.  It's easier to deal with mounted ramdisks, that if necessary, can be mounted safely over top of existing structures, than arbitrarily erasing potentially large parts of a file system without a safe recovery mechanism.

Unmounting a ramdisk is much faster than removing or erasing a potentially large cashe set as well.

## NOTE:

The code has two active branches, ux (not necessarily stable) and master (stable).  The goal is to only merge to ux to master when functionality is stable and tests have passed.

Initially developed for python 2.6, but code has since been migrated to 3.10+.  Not believed to work on the python 2 branch any longer.

## Used As a [Python library](src/Docs/README.md) - Developed for macOS, Linux and Windows

### macRamdisk

Tested on macOS Sequoia, Sierra, Ventura, Sonoma, Tahoe and Golden Gate.

Instantiating the RamDisk class will create a ramdisk that you can use - in chunks of 1Mb.

Ramdisks do not need to be managed by root on macOS.   Tests & DevOps creating and managing ramdisks can be run as a user.

### Linux

#### linuxTmpfsRamdisk

Tested on Rocky 9, 10, Alma 10, Ubuntu 24.04 and 26.04 as well as Debian 13.

Ramdisk class that can use either current method for creating a ramdisk on Linux, currentlyworking on a tmpfs version....  Tests & DevOps creating and managing ramdisks must be carefully managed by root.

### For Windows

#### winAIMRamdisk

Tested on Windows 11 x86_64 and Windows 11 arm64

AIM - whose predecessor is ImDisk. Dropping the work so far with ImDisk since it
is EOL and doesn't officially support Windows 11.  The "aim_ll.exe" must be installed
and set up prior to using this project.

NOTE: The aim_ll.exe software must be acquired from 
[Arsenal Recon](https://github.com/ArsenalRecon/Arsenal-Image-Mounter/tree/master/Command%20line%20applications?)

Please be sure to adhere to the Software License appropriate for your use!

### ramdisk

Will correctly generate either a macRamdisk on macOS or a linuxTmpfsRamdisk (by default) on Linux, and winAIMRamdisk for windows, depending on which OS kernel one is running on.

-----

# In progress work:

## Languages

The origional ramdisk project is written/tested in only python v3.10+, but examples do not work (specifically ramdisk-setup.py) with the latest version of python, as some of the libraries it depends on are behind the cutting edge version of python.

Future plans to duplicate libraries, tests and examples in other languages as well.  Current ports are in proccess to language targets are C++, Go and Rust, all cross platform, like the original python project.  

[Ports](./src/ports/) have been primarily executed with [grok](http://grok.com), but are all still in various stages of progress on the various platforms.  Each ported language should have it's own set of readme's on setting up build environments, compiling and running.

-----

# Tracking - Eisenban - Kanban board for the project

Each language should have an eisenban based Kanban board.

The primary/base project project board can be found at:

``` bash
src/python-ramdisk/ramdiskBoard
```

Ported project boards can be found at:

``` bash
src/ports/cpp/ramdisk-cppBoard
src/ports/golang/ramdisk-goBoard
src/ports/rust/ramdisk-rsBoard
```

Eisenban package can be found at:  https://github.com/clockworksspheres/eisenban

-----

## Contributions

Very greatful for any contributions/pull requests to help with the project!
