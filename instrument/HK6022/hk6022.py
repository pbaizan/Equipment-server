import libusb1
import usb1
import os
from struct import pack
import time
import array
import base64

from Firmware import dso6022be_firmware

class HK6022BE(object):
    
    FIRMWARE_VERSION = 0x0210
    NO_FIRMWARE_VENDOR_ID = 0x04B4
    FIRMWARE_PRESENT_VENDOR_ID = 0x04B5
    PRODUCT_ID_BE = 0x6022

    RW_FIRMWARE_REQUEST = 0xa0
    RW_FIRMWARE_INDEX = 0x00

    SET_NUMCH_REQUEST = 0xe4
    SET_NUMCH_VALUE = 0x00
    SET_NUMCH_INDEX = 0x00

    SET_SAMPLE_RATE_REQUEST = 0xe2
    SET_SAMPLE_RATE_VALUE = 0x00
    SET_SAMPLE_RATE_INDEX = 0x00

    SET_CH1_VR_REQUEST = 0xe0
    SET_CH1_VR_VALUE = 0x00
    SET_CH1_VR_INDEX = 0x00

    SET_CH2_VR_REQUEST = 0xe1
    SET_CH2_VR_VALUE = 0x00
    SET_CH2_VR_INDEX = 0x00

    SET_AC_DC_REQUEST = 0xe5
    SET_AC_DC_VALUE = 0x00
    SET_AC_DC_INDEX = 0x00

    TRIGGER_REQUEST = 0xe3
    TRIGGER_VALUE = 0x00
    TRIGGER_INDEX = 0x00

    AC = 0
    DC = 1
    AC_AC = 0x00
    AC_DC = 0x01
    DC_AC = 0x10
    DC_DC = 0x11

    def __init__(self):
        self.device = None
        self.device_handle = None
        self.context = usb1.USBContext()
        self.is_device_firmware_present = False
        self.supports_single_channel = False
        self.is_iso = False
        self.packetsize = None
        self.num_channels = 2
        self.ac_dc_status = 0x11
        self.VID=self.NO_FIRMWARE_VENDOR_ID
        self.PID=self.PRODUCT_ID_BE
        self.calibration = None
        self.calibration_ext = None
        self.offset1 = { 1:0, 2:0, 5:0, 10:0 }
        self.offset2 = { 1:0, 2:0, 5:0, 10:0 }
        self.gain1 = { 1:1.01, 2:1.01, 5:0.99, 10:1.0 }
        self.gain2 = { 1:1.01, 2:1.01, 5:0.99, 10:1.0 }

    def setup(self):
        self.device = (
            self.context.getByVendorIDAndProductID(
                self.FIRMWARE_PRESENT_VENDOR_ID, self.PRODUCT_ID_BE, skip_on_error=True, skip_on_access_error=True
            )
         or self.context.getByVendorIDAndProductID(
                self.NO_FIRMWARE_VENDOR_ID, self.PRODUCT_ID_BE, skip_on_error=True, skip_on_access_error=True
            )
        )
        if self.device:
            self.supports_single_channel = \
            self.is_device_firmware_present = (
                  self.device.getVendorID() == self.FIRMWARE_PRESENT_VENDOR_ID
              and self.device.getbcdDevice() == self.FIRMWARE_VERSION
            ) # latest custom FW loaded
            return True
    
    def open_handle(self):
        if self.device_handle:
            return True
        if not self.device and not self.setup():
            return False
        self.device_handle = self.device.open()
        if os.name == 'posix' and self.device_handle.kernelDriverActive(0):
            self.device_handle.detachKernelDriver(0)
        try:
            self.device_handle.claimInterface(0)
        except Exception as e:
            print( "ERROR")
            return False
        if self.is_device_firmware_present:
            self.set_num_channels(2)
            self.set_interface(0)
        return True
    
    def close_handle(self, release_interface=False):

        if not self.device_handle:
            return True
        try:
            if release_interface:
                self.device_handle.releaseInterface(0)
            self.device_handle.close()
        except Exception as e:
            print( "error")
            return False
        self.device_handle = None
        return True
    
    def set_num_channels(self, nchannels, timeout=0):

        if not self.supports_single_channel:
            return False
        assert nchannels == 1 or nchannels == 2
        if not self.device_handle:
            assert self.open_handle()
        bytes_written = self.device_handle.controlWrite(0x40, self.SET_NUMCH_REQUEST,
                                                        self.SET_NUMCH_VALUE,
                                                        self.SET_NUMCH_INDEX,
                                                        pack("B", nchannels), timeout=timeout)
        assert bytes_written == 0x01
        self.num_channels = nchannels
        return True
    
    def set_interface(self, alt):
        """
        :param int alt: The interface to use.  Values are
                           0 <-> Bulk transfer
                           1 <-> Fastest Iso transfer
                           2 <-> Slower Iso transfer (needs less usb bandwidth)
                           3 <-> Even slower Iso transfer
        :return: True if successful. May assert or raise various libusb errors if something went wrong.
        """
        if not self.device_handle:
            assert self.open_handle()
        self.device_handle.setInterfaceAltSetting(0, alt)
        endpoint_info = self.device[0][0][alt][0]
        self.is_iso = ((endpoint_info.getAttributes() & libusb1.LIBUSB_TRANSFER_TYPE_MASK)
                       == libusb1.LIBUSB_TRANSFER_TYPE_ISOCHRONOUS)
        maxpacketsize = endpoint_info.getMaxPacketSize()
        self.packetsize = ((maxpacketsize >> 11)+1) * (maxpacketsize & 0x7ff)
        return True
    
    def flash_firmware(self, firmware=None, supports_single_channel=True, timeout=60):
        
        if not self.device_handle:
            assert self.open_handle()
        if self.device.getProductID() == self.PRODUCT_ID_BE:
            firmware = dso6022be_firmware
        else:
            return False
        for packet in firmware:
            bytes_written = self.device_handle.controlWrite(0x40, self.RW_FIRMWARE_REQUEST,
                                                            packet.value, self.RW_FIRMWARE_INDEX,
                                                            packet.data, timeout=timeout)
            assert bytes_written == packet.size
        self.close_handle(release_interface=False)
        time.sleep(.5)
        while not self.setup():
            time.sleep(0.1)
        self.supports_single_channel = supports_single_channel
        self.open_handle()
        return self.is_device_firmware_present
    
    def set_sample_rate(self, rate_index, timeout=0):
        """
        :param rate_index: The rate_index. These are the keys for the SAMPLE_RATES dict for the Oscilloscope object.
                           Common rate_index values and actual sample rate per channel:
                           102 <->  20 kS/s
                           103 <->  32 kS/s
                           104 <->  40 kS/s
                           105 <->  50 kS/s
                           106 <->  64 kS/s
                           110 <-> 100 kS/s
                           113 <-> 128 kS/s
                           120 <-> 200 kS/s
                           140 <-> 400 kS/s
                           150 <-> 500 kS/s
                             1 <->   1 MS/s
                             2 <->   2 MS/s
                             3 <->   3 MS/s
                             4 <->   4 MS/s
                             5 <->   5 MS/s
                             6 <->   6 MS/s
                             8 <->   8 MS/s
                            10 <->  10 MS/s
                            12 <->  12 MS/s
                            15 <->  15 MS/s
                            16 <->  16 MS/s
                            24 <->  24 MS/s
                            30 <->  30 MS/s
                            48 <->  48 MS/s

                           Other values are not supported.
        :param timeout:
        :return: True if successful. This method may assert or raise various libusb errors if something went wrong.
        """
        if not self.device_handle:
            assert self.open_handle()
        bytes_written = self.device_handle.controlWrite(0x40, self.SET_SAMPLE_RATE_REQUEST,
                                                        self.SET_SAMPLE_RATE_VALUE,
                                                        self.SET_SAMPLE_RATE_INDEX,
                                                        pack("B", rate_index), timeout=timeout)
        assert bytes_written == 0x01
        return True
    
    def set_ch1_voltage_range(self, range_index, timeout=0):
        """
        :param range_index: A numerical constant, which determines the devices range by the following formula:
                            range := +/- 5.0 V / (range_indeX).
        range_idex: 0x01, 0x02, 0x05, and 0x0a,
        :param timeout: (OPTIONAL).
        :return: True if successful. This method may assert or raise various libusb errors if something went wrong.
        """
        if not self.device_handle:
            assert self.open_handle()
        bytes_written = self.device_handle.controlWrite(0x40, self.SET_CH1_VR_REQUEST,
                                                        self.SET_CH1_VR_VALUE,
                                                        self.SET_CH1_VR_INDEX,
                                                        pack("B", range_index), timeout=timeout)
        assert bytes_written == 0x01
        return True
    
    def set_ch2_voltage_range(self, range_index, timeout=0):
        """
        :param range_index: A numerical constant, which determines the devices range by the following formula:
                            range := +/- 5.0 V / (range_indeX).
        range index: 0x01, 0x02, 0x05, and 0x0a,
        :param timeout: (OPTIONAL).
        :return: True if successful. This method may assert or raise various libusb errors if something went wrong.
        """
        if not self.device_handle:
            assert self.open_handle()
        bytes_written = self.device_handle.controlWrite(0x40, self.SET_CH2_VR_REQUEST,
                                                        self.SET_CH2_VR_VALUE,
                                                        self.SET_CH2_VR_INDEX,
                                                        pack("B", range_index), timeout=timeout)
        assert bytes_written == 0x01
        return True
    
    def set_ch1_ac_dc(self, ac_dc, timeout=0):
        """
        set AC_DC status of channel 1
        :param ac_dc: the value to set:
        0x00: AC
        0x01: DC
        :param timeout: (OPTIONAL).
        :return: True if successful. This method may assert or raise various libusb errors if something went wrong.
        """
        assert ac_dc == self.AC or ac_dc == self.DC
        if not self.device_handle:
            assert self.open_handle()
        ac_dc_new = ( self.ac_dc_status & 0xF0 ) | ac_dc
        bytes_written = self.device_handle.controlWrite(0x40, self.SET_AC_DC_REQUEST,
                                                        self.SET_AC_DC_VALUE,
                                                        self.SET_AC_DC_INDEX,
                                                        pack("B", ac_dc_new), timeout=timeout)
        assert bytes_written == 0x01
        self.ac_dc_status = ac_dc_new # remember the latest status
        return True
    
    def set_ch2_ac_dc(self, ac_dc, timeout=0):
        """
        set AC_DC status of channel 2
        :param ac_dc: the value to set:
        0x00: AC
        0x01: DC
        :param timeout: (OPTIONAL).
        :return: True if successful. This method may assert or raise various libusb errors if something went wrong.
        """
        assert ac_dc == self.AC or ac_dc == self.DC
        if not self.device_handle:
            assert self.open_handle()
        ac_dc_new = ( self.ac_dc_status & 0x0F ) | ac_dc << 4
        bytes_written = self.device_handle.controlWrite(0x40, self.SET_AC_DC_REQUEST,
                                                        self.SET_AC_DC_VALUE,
                                                        self.SET_AC_DC_INDEX,
                                                        pack("B", ac_dc_new), timeout=timeout)
        assert bytes_written == 0x01
        self.ac_dc_status = ac_dc_new # remember the latest status
        return True
    
    def start_capture(self, timeout=0):
        """
        Tell the device to start capturing samples.
        :param timeout: (OPTIONAL) A timeout for the transfer. Default: 0 (No timeout)
        :return: True if successful. May assert or raise various libusb errors if something went wrong.
        """
        bytes_written = self.device_handle.controlWrite(0x40, self.TRIGGER_REQUEST,
                                                        self.TRIGGER_VALUE, self.TRIGGER_INDEX,
                                                        b'\x01', timeout=timeout)
        return bytes_written == 1


    def stop_capture(self, timeout=0):
        """
        Tell the device to stop capturing samples.  This is only supported
        with the custom firmware.
        :param timeout: (OPTIONAL) A timeout for the transfer. Default: 0 (No timeout)
        :return: True if successful. May assert or raise various libusb errors if something went wrong.
        """
        bytes_written = self.device_handle.controlWrite(0x40, self.TRIGGER_REQUEST,
                                                        self.TRIGGER_VALUE, self.TRIGGER_INDEX,
                                                        b'\x00', timeout=timeout)
        return bytes_written == 1
    
    def read_data(self, data_size=500, raw=False, timeout=0):
        """
        Read both channel's ADC data from the device. No trigger support, you need to do this in software.
        :param data_size: (OPTIONAL) The number of data points for each channel to retrieve. Default: 0x400 points.
        :param raw: (OPTIONAL) Return the raw bytestrings from the scope. Default: Off
        :param timeout: (OPTIONAL) The timeout for each bulk transfer from the scope. Default: 0 (No timeout)
        :return: If raw, two bytestrings are returned, the first for CH1, the second for CH2. If raw is off, two
                 lists are returned (by iterating over the bytestrings and converting to ordinals). The lists contain
                 the ADC value measured at that time, which should be between 0 - 255.

                 If you'd like nicely scaled data, just dump the return lists into the scale_read_data method with
                 your current voltage range setting.

                 This method may assert or raise various libusb errors if something went wrong.
        """
        data_size *= self.num_channels
        if not self.device_handle:
            assert self.open_handle()

        self.start_capture()
        data = self.device_handle.bulkRead(0x86, data_size, timeout=timeout)
        self.stop_capture()
        if self.num_channels == 2:
            chdata = data[::2], data[1::2]
        else:
            chdata = data, b''
        if raw:
            return chdata
        else:
            return array.array('B', chdata[0]), array.array('B', chdata[1])
    


print(ch1_data)
print(ch2_data)
encoded = base64.b64encode(ch1_data)
print(encoded)