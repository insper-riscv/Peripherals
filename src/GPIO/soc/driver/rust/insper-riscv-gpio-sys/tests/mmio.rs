// SPDX-License-Identifier: Apache-2.0
//! Native RAM-backed FFI tests. RAM does not emulate GPIO hardware side effects.
use insper_riscv_gpio_sys as gpio;

#[test]
fn constructor_and_target_layout() {
    assert_eq!(size_of::<gpio::Rv32Gpio>(), 2 * size_of::<usize>());
    assert_eq!(align_of::<gpio::Rv32Gpio>(), align_of::<usize>());

    // Constructors validate arguments without dereferencing the base.
    unsafe {
        assert!(!gpio::Rv32GpioValid(gpio::Rv32GpioNew(0, 4)));
        assert!(!gpio::Rv32GpioValid(gpio::Rv32GpioNew(3, 4)));
    }
}

#[test]
fn pin_indices_reach_the_c_driver_and_link_real_symbols() {
    // Eleven MMIO words are registers, not eleven GPIO pins.
    let mut registers = [0_u32; 11];
    let base = registers.as_mut_ptr() as usize;

    // The array is aligned, remains alive and is exclusively used in this test.
    unsafe {
        let handle = gpio::Rv32GpioNew(base, 4);

        assert!(gpio::Rv32GpioValid(handle));
        assert!(gpio::Rv32GpioPinDirection(
            handle,
            3,
            gpio::kRv32GpioOutputPin,
        ));
        assert_eq!(registers[0], 8);

        assert!(gpio::Rv32GpioPinWrite(handle, 3, true));
        assert_eq!(registers[2], 8);
        assert!(gpio::Rv32GpioPinWrite(handle, 3, false));
        assert_eq!(registers[3], 8);
        assert!(gpio::Rv32GpioPinToggle(handle, 3));
        assert_eq!(registers[4], 8);

        // The C bounds check must reject these before MMIO/bit shifting.
        assert!(!gpio::Rv32GpioPinWrite(handle, 4, true));
        assert!(!gpio::Rv32GpioPinWrite(handle, usize::MAX, true));
        assert_eq!(registers[2], 8);

        registers[9] = 8;
        let mut high = false;

        assert!(gpio::Rv32GpioPinRead(handle, 3, &mut high));
        assert!(high);
        assert!(!gpio::Rv32GpioPinRead(handle, 3, core::ptr::null_mut()));

        assert!(gpio::Rv32GpioPinIrqConfigure(
            handle,
            3,
            gpio::kRv32GpioIrqBothEdges,
        ));
        assert_eq!(registers[5], 8);
        assert_eq!(registers[6], 8);
        assert_eq!(registers[7], 8);
        assert_eq!(registers[10], 0);

        registers[8] = 8;
        let snapshot = gpio::Rv32GpioIrqReadClear(handle);

        assert!(gpio::Rv32GpioIrqContains(snapshot, 3));
        assert_eq!(registers[8], 8); // RAM cannot model read-to-clear.
    }
}
