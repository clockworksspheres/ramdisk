"""
Linux tmpfs ramdisk implementation


"""
#--- Native python libraries
import os
import re
import getpass
import sys
import psutil
from tempfile import mkdtemp
from time import time
from pathlib import Path

# Get the parent directory of the current file's parent directory
#  and add it to sys.path
#parent_dir = Path(__file__).parent
#sys.path.append(str(parent_dir))

#--- non-native python libraries in this source tree
from ramdisk.lib.libHelperExceptions import NotValidForThisOS, SystemToolNotAvailable, UserMustBeRootError, MemoryNotAvailableError
from ramdisk.lib.run_commands import RunWith
from ramdisk.lib.loggers import CyLogger
from ramdisk.lib.loggers import LogPriority as lp
from ramdisk.commonRamdiskTemplate import RamDiskTemplate, BadRamdiskArguments

def UserMustBeRootException(Exception):
    """
    Custom Exception
    """
    def __init__(self,*args,**kwargs):
        Exception.__init__(self,*args,**kwargs)

###############################################################################

class RamDisk(RamDiskTemplate):
    """
    Concrete Linux implementation of the Ramdisk

    Background information
    ----------------------

    http://www.cyberciti.biz/tips/what-is-devshm-and-its-practical-usage.html

    In this example, remount /dev/shm with 8G size as follows:

    # mount -o remount,size=8G /dev/shm

    To be frank, if you have more than 2GB RAM + multiple Virtual machines,
    this hack always improves performance. In this example, you will give you
    tmpfs instance on /disk2/tmpfs which can allocate 5GB RAM/SWAP in 5K inodes
    and it is only accessible by root:

    # mount -t tmpfs -o size=5G,mode=700 tmpfs /disk2/tmpfs

    Where,

    -o opt1,opt2 : Pass various options with a -o flag followed by a comma
                   separated string of options. In this examples, I used the
                   following options:
       remount : Attempt to remount an already-mounted filesystem. In this
                 example, remount the system and increase its size.
       size=8G or size=5G : Override default maximum size of the
                           /dev/shm filesystem. he size is given in bytes,
                           and rounded up to entire pages. The default is half
                           of the memory. The size parameter also accepts a
                           suffix % to limit this tmpfs instance to that
                           percentage of your pysical RAM: the default, when
                           neither size nor nr_blocks is specified, is
                           size=50%. In this example it is set to 8GiB or 5GiB.
                           The tmpfs mount options for sizing ( size,
                           nr_blocks, and nr_inodes) accept a suffix k, m or
                           g for Ki, Mi, Gi (binary kilo, mega and giga) and
                           can be changed on remount.
       nr_inodes=5k : The maximum number of inodes for this instance. The
                      default is half of the number of your physical RAM pages,
                      or (on a machine with highmem) the number of lowmem RAM
                      pages, whichever is the lower.
       mode=700 : Set initial permissions of the root directory.
       tmpfs : Tmpfs is a file system which keeps all files in virtual memory.

    ---------------------------------------------------------------------------

    Another link:
    http://www.jamescoyle.net/how-to/943-create-a-ram-disk-in-linux

    Exerpt:
    mount -t [TYPE] -o size=[SIZE],opt2=[opt2],opt3=[opt3] [FSTYPE] [MOUNTPOINT]
    Substitute the following attirbutes for your own values:

    [TYPE] is the type of RAM disk to use; either tmpfs or ramfs.
    [SIZE] is the size to use for the file system. Remember that ramfs does not
           have a physical limit and is specified as a starting size.
    [FSTYPE] is the type of RAM disk to use; either tmpfs, ramfs, ext4, etc.
    Example:

    mount -t tmpfs -o size=512m tmpfs /mnt/ramdisk

    nr_blocks is not the block size like on macos. The fsHelper for Linux may
    however may provide help to get needed init fs defaults... perhaps like uid,
    gid, size?

    """
    def __init__(self, size, mountpoint, logger, mode=700, uid=None, gid=None, fstype="tmpfs", passwd=""):
        """Initialization method that creates a ramdisk, with the passed in parameters.
        
        Parameters
        ----------

        size: 
             Size of the ramdisk 

        mountpoint:
             Where to mount the disk.  Mountpoint must be a valid directory.

        logger:
             Must be a valid CyLogger - or not passed in at all, and one will
             be created.

        mode:
             Unix file mode.  Default 700.

        uid:
             User ID you want the ramdisk.

        gid:
             Group ID you want the ramdisk.

        fstype:
             Either tmpfs or ramfs.  Note: while you can limit the size of a 
             tmpfs Ramdisk, a ramfs ramdisk will continue to grow until 
             all of computer memory is filled.

        passwd:
             sudo password 

        Returns
        -------

        A ramdisk object, with a ramdisk of the passed in parameters created.
        """
        super(RamDisk, self).__init__(size, mountpoint, logger)
        #####
        # The passed in size of ramdisk should be in 1Mb chunks
        self.module_version = '20160224.032043.009191'
        self.logger = logger
        if not sys.platform.lower().startswith("linux"):
            raise NotValidForThisOS("This ramdisk is only viable for a Linux.")

        if fstype in ["tmpfs", "ramfs"]:
            self.fstype = fstype
            if fstype == "tmpfs":
                self.myRamdiskDev = "/dev/tmpfs"
        else:
            raise BadRamdiskArguments("Not a valid argument for " + \
                                           "'fstype'...")
        '''
        if not os.geteuid() == 0 or passwd:
            raise UserMustBeRootError("You must be root, or have elevated with sudo to use this software...")
        '''

        if isinstance(mountpoint, str):
            self.mntPoint = mountpoint
        else:
            self.mntPoint = mkdtemp()

        if isinstance(mode, int):
            self.mode = mode
        else:
            self.mode = 700

        if not isinstance(uid, int):
            self.uid = os.getuid()
        else:
            self.uid = uid

        if not isinstance(gid, int):
            self.gid = os.getgid()
        else:
            self.gid = gid

        if isinstance(passwd, str):
            self.passwd = passwd
        else:
            passwd = ""

        if isinstance(size, str):
            print(f" -----===+ {size} +===-----")
            if re.match(r"^\d+$", size):
                size = int(size)
            elif re.match(r"^\d+[mM]$", size):
                size = int(re.sub("[Mm]", "", size))
            else:
                raise ValueError("Cannot pass a string in as the size...")
        elif isinstance(size, int):
            self.diskSize = size
        elif isinstance(size, float):
            self.diskSize = int(size)
        else:
            self.diskSize = 500

        #####
        # Initialize the mount and umount command paths...
        #self.mntPoint = mountpoint
        #self.umountPath = ""
        self.getCmds()

        #####
        # Initialize the RunWith helper for executing shelled out commands.
        self.runWith = RunWith(self.logger)
        #self.runWith.getNlogReturns()
        self.success = self._mount()
        self.logger.log(lp.DEBUG, "Finishing linux ramdisk init...")


    ###########################################################################

    def getCmds(self):
        """
        Acquire the paths for mount and umount on the system...


        """
        success = False
        paths = ["/bin", "/usr/bin", "/sbin", "/usr/sbin", "/usr/local/bin", "/user/local/sbin"]

        #####
        # Look for the mount command
        mountFound = False
        for path in paths:
            possibleFullPath = os.path.join(path, "mount")
            if os.path.exists(possibleFullPath):
                self.mountPath = possibleFullPath
                mountFound = True
                break

        if not mountFound:
            raise SystemToolNotAvailable("Cannot find mount command...")

        #####
        # Look for the umount command
        umountFound = False
        for path in paths:
            possibleFullPath = os.path.join(path, "umount")
            if os.path.exists(possibleFullPath):
                self.umountPath = possibleFullPath
                umountFound = True
                break

        if not umountFound:
            raise SystemToolNotAvailable("Cannot find umount command...")

        #####
        # Figure out if this method was successfull or not.
        if mountFound and umountFound:
            success = True

        return success

    ###########################################################################

    def buildCommand(self):
        """
        Build a command based on the "fstype" passed in.

        For more options on the tmpfs filesystem, check the mount manpage.


        """
        command=None
        if self.fstype == "ramfs":
            command = [self.mountPath, "-t", "ramfs"]
        elif self.fstype == "tmpfs":
            if self.__isMemoryAvailable():
                options = ["size=" + str(self.diskSize) + "m"]
                options.append("uid=" + str(self.uid))
                options.append("gid=" + str(self.gid))
                options.append("mode=" + str(self.mode))

                command = [self.mountPath, "-t", "tmpfs", "-o",
                       ",".join(options), "tmpfs", self.mntPoint]
                self.logger.log(lp.DEBUG, "command: " + str(command))
                #/bin/mount -t tmpfs  -o size=500m,uid=0,gid=0,mode=700 /tmp/tmp0gnLNt
            else:
                raise ValueError("Ramdisk won't fit in memory...")
        return command

    ###########################################################################

    def _format(self) :
        """
        One can't really format a tmpfs disk, so this will mimic a format
        by unmounting an recreating the disk.


        """
        success = False
        successOne = self.umount()
        successTwo = self._mount()
        if successOne and successTwo:
            success = True
        return success

    ###########################################################################

    def _mount(self) :
        """
        Mount the disk


        """
        success = False

        if not os.path.exists(self.mntPoint):
            if not self.mntPoint:
                self.mntPoint = mkdtemp()
            os.makedirs(self.mntPoint, exist_ok=True)
            self.logger.log(lp.DEBUG, "Created mount point")
        elif os.path.exists(self.mntPoint) and not os.path.isdir(self.mntPoint):
            # Cannot use mkdtmp here because it will make the directory on
            # the root filesystem instead of the ramdisk, then it will try
            # to link across filesystems which won't work
            tmpdir = self.mntPoint + "." + str(time())
            os.rename(self.mntPoint, tmpdir)
            os.mkdir(self.mntPoint)

        command = self.buildCommand()
        self.logger.log(lp.WARNING, "Command: " + str(command))
        self.runWith.setCommand(command)

        # self.logger.log(lp.WARNING, "p: " + self.passwd)
        if os.geteuid() != 0 and self.passwd:
            output, error, returncode = self.runWith.runWithSudo(self.passwd)
        elif os.geteuid() != 0 and not self.passwd:
            self.passwd = getpass.getpass()
            output, error, returncode = self.runWith.runWithSudo(self.passwd)
        else:
            if not os.geteuid() == 0 or self.passwd:
                raise UserMustBeRootError("You must be root, or have elevated with sudo to use this software...")
            output, error, returncode = self.runWith.communicate()
        #####
        # set user/group permissions??
        self.logger.log(lp.DEBUG, "output    : " + str(output))
        self.logger.log(lp.DEBUG, "error     : " + str(error))
        self.logger.log(lp.DEBUG, "returncode: " + str(returncode))

        if not error:
            success = True
            self.logger.log(lp.DEBUG, "Damn it Jim! The Damn Thing worked!!!")
        self.getNlogData()
        return success

    ###########################################################################

    def remount(self, size=0, mountpoint="", mode=700, uid=None, gid=None):
        """
        Use the tmpfs ability to be remounted with different options

        If bad input is given, the previous values will be used.


        """
        #####
        # Input Validation:
        #####
        # tmpfs is the only viable ramdisk that handles remounting ok.
        # this includes mouting tmpfs with msdos, ext2,3,4, etc.
        if not self.fstype == "tmpfs":
            raise BadRamdiskArguments("Can only use 'remount' with " + \
                                           "tmpfs...")
        if size and isinstance(size, int):
            self.diskSize = size

        if mountpoint and isinstance(mountpoint, type.string):
            self.mntPoint = mountpoint

        if mode and isinstance(mode, int):
            self.mode = mode

        if uid and isinstance(uid, int):
            self.uid = uid

        if gid and isinstance(gid, int):
            self.gid = gid

        self.buildCommand()
        self._mount()

    ###########################################################################

    def unmount(self) :
        """
        Unmount the disk
        """
        success = False

        command = [self.umountPath, self.mntPoint]
        self.runWith.setCommand(command)
        self.runWith.communicate()
        _, reterr, _ = self.runWith.getNlogReturns()
        if not reterr:
            success = True

        return success

    ###########################################################################

    def umount(self):
        """
        Unmount the disk


        """
        success = False

        success = self.unmount()
        return success

    ###########################################################################

    def detach(self) :
        """
        Unmount the disk


        """
        success = False

        success = self.umount()

        return success

    ###########################################################################

    def __isMemoryAvailable(self):
        """
        Check to make sure there is plenty of memory of the size passed in
        before creating the ramdisk

        Must be over-ridden to provide OS/Method specific functionality

        Returns
        -------
        int
             Size in Mb of free memory
        """
        success = False

        self.free = 0
        mem = psutil.virtual_memory()
        self.free = int(mem.free / (1024 ** 2))

        print("Memory free = " + str(self.free))

        if int(self.free) > int(float(self.diskSize)):
            success = True
        else:    
            raise MemoryNotAvailableError("Memory Not Available for Creating the Ramdisk, Free up Memory to Create a Ramdisk...")

        return success

    ###########################################################################

    def getVersion(self):
        """
        Getter for the version of the ramdisk


        """
        return self.module_version

###############################################################################

def detach(mnt_point="", logger=False):
    """
    Mirror for the unmount function...


    """
    success = umount(mnt_point, logger)
    return success

###############################################################################

def umount(mnt_point="", logger=False, password=""):
    """
    Unmount the ramdisk


    """
    success = False
    if mnt_point:

        paths = ["/bin", "/usr/bin", "/sbin", "/usr/sbin", "/usr/local/bin", "/user/local/sbin"]

        #####
        # Look for the umount command
        umountFound = False
        umountPath = ""
        for path in paths:
            possibleFullPath = os.path.join(path, "umount")
            if os.path.exists(possibleFullPath):
                umountPath = possibleFullPath
                umountFound = True

        if not umountFound:
            raise SystemToolNotAvailable("Cannot find umount command...")

        #####
        # Run the umount command...
        runWith = RunWith(logger)
        command = [umountPath, mnt_point]
        runWith.setCommand(command)
        #runWith.communicate()
        retval, _, _ = runWith.runWithSudo(password.strip())
        #retval, reterr, retcode = runWith.getNlogReturns()
        #logger.log(lp.INFO, "RETURNS: " + retval)
        #if not reterr:
        if retval:
            success = True

    return success

###############################################################################

def  unmount(mnt_point="", logger=False, password=""):
    '''
    mirror functioin for umount
    '''
    success = False
    if mnt_point:

        paths = ["/bin", "/usr/bin", "/sbin", "/usr/sbin", "/usr/local/bin", "/user/local/sbin"]

        #####
        # Look for the umount command
        umountFound = False
        umountPath = ""
        for path in paths:
            possibleFullPath = os.path.join(path, "umount")
            if os.path.exists(possibleFullPath):
                umountPath = possibleFullPath
                umountFound = True

        if not umountFound:
            raise SystemToolNotAvailable("Cannot find umount command...")

        #####
        # Run the umount command...
        runWith = RunWith(logger)
        command = [umountPath, mnt_point]
        runWith.setCommand(command)
        #runWith.communicate()
        retval, _, _ = runWith.runWithSudo(password.strip())
        #retval, reterr, retcode = runWith.getNlogReturns()
        print("RETURNS: " + retval)
        #self.logger.log(lp.INFO, "RETURNS: " + retval)
        #if not reterr:
        if retval:
            success = True

    return success

###############################################################################

def  eject(mnt_point="", logger=False, password=""):
    '''
    mirror function for umount
    '''
    logger = CyLogger()
    logger.initializeLogs()
    runWith = RunWith(logger)
    success = False
    if mnt_point:

        paths = ["/bin", "/usr/bin", "/sbin", "/usr/sbin", "/usr/local/bin", "/user/local/sbin"]

        #####
        # Look for the umount command
        umountFound = False
        umountPath = ""
        for path in paths:
            possibleFullPath = os.path.join(path, "umount")
            if os.path.exists(possibleFullPath):
                umountPath = possibleFullPath
                umountFound = True

        if not umountFound:
            raise SystemToolNotAvailable("Cannot find umount command...")

        #####
        # Run the umount command...
        try:
            runWith = RunWith(logger)
            command = [umountPath, mnt_point]
            runWith.setCommand(command)
            #runWith.communicate()
            retval, _, _ = runWith.runWithSudo(password.strip())
            #retval, reterr, retcode = runWith.getNlogReturns()
            logger.log(lp.INFO, "RETURNS: " + retval)
            success = True
        except OSError:
            print("OSError...")

    return success

###############################################################################

def getMountData(device):
    """
    For macOS, show both mount and diskutil data
    """
    runWith = RunWith()


    #####
    # Set up and run the mount command
    cmd = ["/usr/bin/mount"]

    output = ""

    runWith.setCommand(cmd)
    output, _, _ = runWith.communicate()

    mountInfo = ""

    for line in output.splitlines():
        for item in line.split():
            if re.search(f"^{device}$", item):
                mountInfo = line
                break

    message = f"mountLine:\n{mountInfo}"

    return message, mountInfo


###############################################################################

def getMountDisks():
    """
    should return the a dictionary with {device: diskName, ...} that contains
    every mounted disk
    """
    print("Entering getMountedDisks")

    runWith = RunWith()
    diskDict = {}
    retval = ""

    #####
    # mount, to use device to get mount name
    cmd = ["mount"]
    runWith.setCommand(cmd)
    runWith.communicate()
    retval, _, _ = runWith.getNlogReturns()

    print(f"retval: {retval}")

    systemDisks = ["/dev/shm", "/run", "/run/credentials/systemd-journald.service",
                   "/run/credentials/systemd-resolved.service", "/run/snapd/ns", "/var/snap"]

    for line in retval.splitlines():
        if line:
            # print("Parsing mount command output...")
            name = line.split()[2].strip()
            #print(str(name))
            if "tmpfs" != line.split()[0].strip():
                continue
            if re.match(r"/run/user/\d+$", name) or \
               re.match("^/tmp$", name) or \
               re.match("^/run/lock$", name):
                continue
            if re.search("/var/snap", name):
                continue
            if any(name in item for item in systemDisks):
                continue
            if any(item in name for item in systemDisks):
                continue
            if name not in systemDisks:
                print(name)
                diskDict[name] = "/dev/tmpfs"
                continue
            else:
                continue


    print(f"MountedDisks: {diskDict}")
    return diskDict


