# SPDX-License-Identifier: GPL-2.0
#
# Makefile for the Linux fat filesystem support.
#

obj-$(CONFIG_FAT_FS) += fat.o
obj-$(CONFIG_VFAT_FS) += vfat.o
obj-$(CONFIG_MSDOS_FS) += msdos.o

fat-y := fat16_linux_cache.o fat16_linux_dir.o fat16_linux_fatent.o fat16_linux_file.o fat16_linux_inode.o fat16_linux_misc.o fat16_linux_nfs.o
vfat-y := fat16_linux_namei_vfat.o
msdos-y := fat16_linux_namei_msdos.o


