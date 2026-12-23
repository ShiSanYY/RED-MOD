.text
.globl environment_fixture
.globl environment_fixture_point
environment_fixture:
    vmovss 0x248(%rcx), %xmm3
    vmovaps %xmm1, %xmm0
environment_fixture_point:
    vaddss %xmm0, %xmm3, %xmm3
    vmovss %xmm3, 0x248(%rcx)
    vmovss %xmm1, 0x254(%rcx)
    retq
.globl wind_fixture
.globl wind_fixture_point
wind_fixture:
    pushq %rdi
    movq %rcx, %rdi
wind_fixture_point:
    vaddss 0x3c0(%rdi), %xmm1, %xmm2
    vmovss 0x248(%rdi), %xmm1
    vmovss %xmm2, 0x3c0(%rdi)
    popq %rdi
    retq
.globl water_fixture
.globl water_fixture_point
water_fixture:
    vmovaps %xmm1, %xmm2
    vaddss (%rcx), %xmm2, %xmm1
water_fixture_point:
    vmovss %xmm1, (%rcx)
    vmovss %xmm2, 4(%rcx)
    retq
