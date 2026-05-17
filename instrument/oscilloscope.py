from HK6022.hk6022 import HK6022BE
import math
import statistics
import base64

class Channel(object):
    def __init__(self):
        self.EnableChannel = 1
        self.VerticalCoupling = 1
        self.VerticalRange = 8
        self.VerticalOffset = 0
        self.ProbeAttenuation = 1

class Oscilloscope(object):
    string_gnd = "cec9cbcacacbcbcccbc9c8cbc7cacacdc9cdc9cacacdcacacacac9c9cac7cacac7c6cbc8c9c9ccc9cac8cacac9cccac9c8cacacbcdcacbc9c8cac8c7cdcbc9c8cecbc6c9c8cbcac5c9cbcacac9cacac7cccaccc6ccc9c9c8cacac9c9c9cacecbcccdcccbcacbcdcacacbcccbcac9cdc9cac8cac8cbc9cacaccc9cacbc9cccac9c9cbcbcbc9c7cacbcccdcac9cbc9cac8cbc7cdcacacdcbc7cac9c9cacecac9cac9cbc9c9c8cbcaccc9c7cdcac5cbc9cdcdc9cac9cdc7cacacccacecacacac8c9cacbc9c8c9cdc9c8cbc8cbcccacacac9cccccac9cac9cbcbc8cac7cac9cacbc8cbcccccec9c9cbcac6cdc8cccbcacacec9cecacbcdc9cacac9c9c9cdc9cac6cacbcbccc9cbcac6cacacdcac8c9cacacacbcbcacacdc9cacac8c8c9cac6cbc9ccc8cac9cbcacacbc9cacacdc9cec8c9cbcecccfc7c9cacbc8cbc9cacac9ccc7c8cbccc8cccacacac9cac9caccc6c9c9cacbc8cbcac5cdc7cbc9cac9cec6cacbc9c7c7cacbcac6cacacbcbcbcccbcacacac8c9cbcdcacaccc9c9c9c9cac8cac8cacbcacac9cac7cec9cacbcaccc7ccc9cacbcdc9c8c9cacccccacacacac9cbc9c8cbcac9cdc9cdc9c9cdc9ccc9cbc7cccac7c8ccc9cccbcbcdc7cacbcbc9cacacdccc7c8cbc9cbcbc7ccc6c7ccc8c7cdcdc7c9c8c9cdcacac7c8c9cbc9cac9c6c9caccccc8cac9cbcbcacac8cacbc7cbcdc9c8cbc9"

    def __init__(self):
        self.Autoscale = 0
        self.MinSampleRate = 2500
        self.SampleRate = 25000.00
        self.RefPosition = 50
        self.RecordLength = 500
        self.Channels = [Channel(), Channel()]
        self.channel1gain = 1.0
        self.channel2gain = 1.0
        self.TriggerReceived = "0"
        self.TriggerSource = 0
        self.TriggerSlope = 0
        self.TriggerCoupling = 1
        self.TriggerLevel = 0
        self.TriggerHoldoff = 0
        self.TriggerDelay = 0
        self.TriggerMode = 2  # Autolevel
        self.TriggerTimeout = 2
        self.TriggerLevelReceive = 0.0
        self.Measurement1 = 0.0
        self.Measurement2 = 0.0
        self.Measurement3 = 0.0
        self.Measurement1Channel = 0  # Medida 1 con respecto al canal 1
        self.Measurement1Selection = 4000  # Medida 1 de tipo None
        self.Measurement2Channel = 0  # Medida 2 con respecto al canal 1
        self.Measurement2Selection = 4000  # Medida 2 de tipo None
        self.Measurement3Channel = 0  # Medida 3 con respecto al canal 1
        self.Measurement3Selection = 4000  # Medida 3 de tipo None
        self.scope = HK6022BE()
        self.scope.setup()
        self.scope.open_handle()
        if (not self.scope.is_device_firmware_present):
            self.scope.flash_firmware()
        
    def setup(self):
        self.scope.set_num_channels(2)
        samplerate = (1/self.SampleRate)*1000 # pasamos de Hz/div a Ks/s
        if samplerate < 1e3:
            sample_id = int(round(100 + samplerate/10)) # 20k..500k -> 102..150
        else:
            sample_id = int(round(samplerate/1e3)) # 1000k -> 1
        self.scope.set_sample_rate(sample_id)
        if self.Channels[0].EnableChannel:
            self.scope.set_ch1_voltage_range(self.get_voltageId(self.Channels[0].VerticalRange))
            self.channel1gain = self.get_gain_factor(self.Channels[0].VerticalRange)
        else:
            self.scope.set_ch1_voltage_range(0x01)
        if self.Channels[1].EnableChannel:
            self.scope.set_ch2_voltage_range(self.get_voltageId(self.Channels[1].VerticalRange))
            self.channel2gain = self.get_gain_factor(self.Channels[1].VerticalRange)
        else:
            self.scope.set_ch2_voltage_range(0x01)
        self.scope.set_ch1_ac_dc(False)
        self.scope.set_ch2_ac_dc(False)
        if self.Channels[0].VerticalCoupling == "ac":
            self.scope.set_ch1_ac_dc(True)
        elif self.Channels[0].VerticalCoupling == "dc":
            self.scope.set_ch1_ac_dc(False)
        elif self.Channels[0].VerticalCoupling == "gnd":
            self.scope.set_ch1_ac_dc(False)
        else:
            self.scope.set_ch1_ac_dc(False)
        if self.Channels[1].VerticalCoupling == "ac":
            self.scope.set_ch2_ac_dc(True)
        elif self.Channels[1].VerticalCoupling == "dc":
            self.scope.set_ch2_ac_dc(False)
        elif self.Channels[1].VerticalCoupling == "gnd":
            self.scope.set_ch2_ac_dc(False)
        else:
            self.scope.set_ch2_ac_dc(False)
        self.channel1gain = self.Channels[0].VerticalRange * self.Channels[0].ProbeAttenuation
        self.channel2gain = self.Channels[1].VerticalRange * self.Channels[1].ProbeAttenuation
    
    def run(self):
        if self.TriggerMode == 2:
            ch1_data, ch2_data = self.scope.read_data(data_size=self.RecordLength, raw=True)
        else:
            ch1_data, ch2_data = self.scope.read_data(data_size=self.RecordLength*6, raw=True)
            ch1_data, ch2_data = self.searchTriggerPoint(ch1_data, ch2_data)
            if ch1_data == 2 and ch2_data == 2: # Si no ha disparado el trigger enviamos una captura inmediate como el visir original
                ch1_data, ch2_data = self.scope.read_data(data_size=self.RecordLength, raw=True)
        if  self.Channels[0].VerticalCoupling == "gnd":
            temp = bytearray.fromhex(self.string_gnd)
            for i in range(0,self.RecordLength):
                if i < 500:
                    ch1_data[i] = temp[i]
                else:
                    ch1_data[i] = temp[i-500]
        if  self.Channels[1].VerticalCoupling == "gnd":
            temp = bytearray.fromhex(self.string_gnd)
            for i in range(0,self.RecordLength):
                if i < 500:
                    ch2_data[i] = temp[i]
                else:
                    ch2_data[i] = temp[i-500]
        ch1_values = bytearray()
        ch2_values = bytearray()
        for data in ch1_data:
            data = int(self.channel1gain*int(data))
            if data > 0xFF:
                data = 0xFF
            ch1_values.append(data)
        for data in ch2_data:
            data = int(self.channel2gain*int(data))
            if data > 0xFF:
                data = 0xFF
            ch2_values.append(data)
        if self.Measurement1Selection != 4000:
            self.Measurement1 = self.getMeasurement1(ch1_values, ch2_values)
        else:
            self.Measurement1 = 0.0
        if self.Measurement2Selection != 4000:
            self.Measurement2 = self.getMeasurement2(ch1_values, ch2_values)
        else:
            self.Measurement2 = 0.0
        if self.Measurement3Selection != 4000:
            self.Measurement3 = self.getMeasurement3(ch1_values, ch2_values)
        else:
            self.Measurement3 = 0.0
        return self.getResponse("fetch", ch1_values, ch2_values)
    
    def getResponse(self, command, ch1_values, ch2_values):
        if command == "fetch data":
            response = "\n21\t 1 "
        elif command == "fetch":
            response = "\n21\t 2 "
        response += str(self.SampleRate) + " "
        response += str(self.RecordLength) + " "
        response += str(2) + " " # Numero de canales
        response += "channel1 "
        response += str(self.Channels[0].ProbeAttenuation) + " "
        response += str(self.Channels[0].VerticalRange) + " "
        response += str(self.Channels[0].VerticalOffset) + " "
        response += str(self.channel1gain) + " "
        response += "base64 \n" + base64.b64encode(ch1_values).decode("utf-8") + " "
        response += "channel2 "
        response += str(self.Channels[1].ProbeAttenuation) + " "
        response += str(self.Channels[1].VerticalRange) + " "
        response += str(self.Channels[1].VerticalOffset) + " "
        response += str(self.channel2gain) + " "
        response += "base64 \n" + base64.b64encode(ch2_values).decode("utf-8") + " "
        response += str(self.Measurement1) + " "
        response += str(self.Measurement2) + " "
        response += str(self.Measurement3) + " "
        response += str(self.TriggerReceived) + " "
        response += str(self.TriggerLevel)
        return response
             
    def get_voltageId(self, VerticalRange):
        if VerticalRange == 5:
            return 0x01
        elif VerticalRange == 2:
            return 0x02
        elif VerticalRange == 1:
            return 0x05
        elif VerticalRange == 0.5:
            return 0x0A
        elif VerticalRange == 0.2:
            return 0x0A
        elif VerticalRange == 0.05:
            return 0x0A
        elif VerticalRange == 0.02:
            return 0x0A
        elif VerticalRange == 0.001:
            return 0x0A
        elif VerticalRange == 0.002:
            return 0x0A
        elif VerticalRange == 0.0001:
            return 0x0A
        else:
            return 0x01
    
    def get_gain_factor(self,  VerticalRange):
        if VerticalRange == 5:
            return 0.0
        elif VerticalRange == 2:
            return 1.25
        elif VerticalRange == 1:
            return 0.0
        elif VerticalRange == 0.5:
            return 0.0
        elif VerticalRange == 0.2:
            return 2.5
        elif VerticalRange == 0.05:
            return 10.0
        elif VerticalRange == 0.02:
            return 25.0
        elif VerticalRange == 0.001:
            return 100.0
        elif VerticalRange == 0.002:
            return 200.0
        elif VerticalRange == 0.0001:
            return 1000.0
        else:
            return 0.0
        
    def searchTriggerPoint(self, sample_ch1, sample_ch2):
        if (self.TriggerSlope == "Positive"):
            slope = 1
        elif (self.TriggerSlope == "Negative"):
            slope = -1
        else:
            return 0,0
        channel = self.TriggerSource
        if channel == "Channel1":
            sample = self.byteArrayToIntArray(sample_ch1)
        elif channel == "Channel2":
            sample = self.byteArrayToIntArray(sample_ch2)
        else:
            return 1,1
        if slope == 1:
            for i in range(1,len(sample)):
                if sample[i] >= self.TriggerLevel and sample[i-1] <= self.TriggerLevel:
                    init_point = i
                    break
        elif slope == -1:
            for i in range(1,len(sample)):
                if sample[i] <= self.TriggerLevel and sample[i-1] >= self.TriggerLevel:
                    init_point = i
                    break
        if (len(sample)-init_point) >= self.RecordLength:
            return sample_ch1[init_point:init_point+self.RecordLength], sample_ch2[init_point:init_point+self.RecordLength]
        else:
            return 2,2
        
    def getMeasurement1(self, data_ch1, data_ch2):
        if self.Measurement1Channel == 0: # Medida en el canal 1
            return self.getMeasurements (data_ch1)
        elif self.Measurement1Channel == 1: # Medida en el canal 1
            return self.getMeasurements (data_ch2)
        
    def getMeasurement2(self, data_ch1, data_ch2):
        if self.Measurement2Channel == 0: # Medida en el canal 1
            return self.getMeasurements (data_ch1)
        elif self.Measurement2Channel == 1: # Medida en el canal 1
            return self.getMeasurements (data_ch2)
        
    def getMeasurement3(self, data_ch1, data_ch2):
        if self.Measurement3Channel == 0: # Medida en el canal 1
            return self.getMeasurements (data_ch1)
        elif self.Measurement3Channel == 1: # Medida en el canal 1
            return self.getMeasurements (data_ch2)
        
    def getMeasurements (self, data):
        data = self.byteArrayToIntArray(data)
        if self.Measurement1Selection == 1006 or self.Measurement1Selection == 6:
            return max(data)
        elif self.Measurement1Selection == 1007 or self.Measurement1Selection == 7:
            return min(data)
        elif self.Measurement1Selection == 4: # RMS
            ms = 0
            for y in data:
                ms = ms + y**2
            ms = ms / len(data)
            return math.sqrt(ms)
        elif self.Measurement1Selection == 10: # Voltage Average
            statistics.mean(data)
        elif self.Measurement1Selection == 2 and self.Measurement1Selection == 3:
            init_point = 0
            end_point = 0
            for i in range[0:len(data)]:
                if data[i] >= self.TriggerLevel and data[i-1] <= self.TriggerLevel:
                    init_point = i
                    break
            for i in range[init_point:len(data)]:
                if data[i] >= self.TriggerLevel and data[i-1] <= self.TriggerLevel:
                    end_point = i
                    break
            samplerate = (1/self.SampleRate)*1000 # pasamos de Hz/div a Ks/s
            period = (end_point - init_point)/samplerate
            if self.Measurement1Selection == 3:
                return period # Retornamos el periodo
            else:
                return 1/period # retornamos la frecuencia
        elif self.Measurement1Selection == 5 or self.Measurement1Selection == 15:
            return max(data) + abs(min(data))
        else:
            return 0.0  
            
    def byteArrayToIntArray(self, Array_data):
        values = []
        for data in Array_data:
           values.append(int.from_bytes(data, "big", signed=True))
        return values   

