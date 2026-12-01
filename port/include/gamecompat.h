/* Ultima VI's own declarations for the runtime's compat.h (runtime/include/compat.h includes
 * this file, force-included into every game source compiled for the host). */
#ifndef PORT_GAMECOMPAT_H
#define PORT_GAMECOMPAT_H

/* ---- the music driver's entries (port/sys/musdrv.c, u6port.h's MUS_DRV) ---- */
void MUSDRV_0(int port);
void MUSDRV_6(void *song);
void MUSDRV_9(void);
void MUSDRV_0xc(int channel, int a, int b);

#endif
