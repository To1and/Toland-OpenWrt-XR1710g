#!/usr/bin/env python3
"""Exercise the exact backported MTU function with simulated Airoha registers."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

text=Path(sys.argv[1]).read_text()
begin=text.index("void airoha_ppe_set_xmit_frame_size(")
end=text.index("\n}",begin)+2
program=r"""
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
typedef uint32_t u32;
struct net_device { u32 mtu; bool running; };
struct airoha_qdma { int id; };
struct airoha_gdm_dev;
struct airoha_gdm_port { int id; struct airoha_gdm_dev *devs[3]; };
struct soc { int num_ppe; };
struct airoha_eth { struct soc *soc; u32 regs[2][4]; };
struct airoha_gdm_dev {
    struct airoha_gdm_port *port; struct airoha_eth *eth;
    struct airoha_qdma *qdma; struct net_device nd;
};
static int ppe_mtu_lock;
#define spin_lock(p) do {assert(!*(p)); *(p)=1;} while (0)
#define spin_unlock(p) do {assert(*(p)); *(p)=0;} while (0)
#define airoha_qdma_deref(d) ((d)->qdma)
#define ARRAY_SIZE(a) ((int)(sizeof(a)/sizeof(a[0])))
#define netdev_from_priv(d) (&(d)->nd)
#define netif_running(nd) ((nd)->running)
#define READ_ONCE(x) (x)
#define max_t(t,a,b) ((t)(a)>(t)(b)?(t)(a):(t)(b))
#define VLAN_ETH_HLEN 18u
#define AIROHA_GDM4_IDX 4
#define REG_PPE_MTU(p,i) ((p)*4+(i)/2)
#define FP_EGRESS_MTU_MASK(i) (0x3fffu<<(((i)%2)*16))
#define __field_prep(mask,v) (((v)<<__builtin_ctz(mask))&(mask))
static void airoha_fe_rmw(struct airoha_eth *e,int reg,u32 mask,u32 value) {
    assert(ppe_mtu_lock && reg>=0 && reg<e->soc->num_ppe*4);
    u32 *p=&e->regs[reg/4][reg%4];
    *p=(*p&~mask)|value;
}
""" + text[begin:end] + r"""
int main(void) {
    struct soc soc={2};
    struct airoha_eth eth={.soc=&soc};
    struct airoha_qdma q0={0}, q1={1};
    struct airoha_gdm_port port={.id=4};
    struct airoha_gdm_dev a={&port,&eth,&q0,{1500,true}};
    struct airoha_gdm_dev b={&port,&eth,&q0,{9000,false}};
    port.devs[0]=&a; port.devs[1]=&b;
    eth.regs[0][3]=eth.regs[1][3]=0x1234;
    airoha_ppe_set_xmit_frame_size(&a);
    for(int p=0;p<2;p++) assert(eth.regs[p][3]==((1518u<<16)|0x1234));
    b.nd.running=true;
    airoha_ppe_set_xmit_frame_size(&a);
    for(int p=0;p<2;p++) assert(eth.regs[p][3]==((9018u<<16)|0x1234));
    b.qdma=&q1; a.nd.mtu=1492;
    airoha_ppe_set_xmit_frame_size(&a);
    for(int p=0;p<2;p++) assert(eth.regs[p][3]==((1510u<<16)|0x1234));
    port.id=2; soc.num_ppe=1;
    airoha_ppe_set_xmit_frame_size(&a);
    assert(eth.regs[0][1]==1510 && eth.regs[1][1]==0 && !ppe_mtu_lock);
}
"""
with tempfile.TemporaryDirectory() as folder:
    exe = str(Path(folder)/"ppe")
    subprocess.run([os.environ.get("HOSTCC","cc"),"-std=c11","-Wall","-Werror","-x","c","-","-o",exe],
                   input=program,text=True,check=True)
    subprocess.run([exe],check=True)
print("PASS: dual/single PPE, MTU 1492/1500/9000, packed neighbor and QDMA selection (simulation)")
