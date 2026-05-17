from instrument.oscilloscope import Oscilloscope, Channel

async def handle_request(request):
    request_split = request.splitlines()
    length = 0
    type = "null"
    content = ""
    for packet_split in request_split:
        if length == 0:
            try:
                length = int(packet_split)
            except:
                return await response_error("Request length error")
        else:
            if type == "null":
                type = packet_split
                if type != "data" or type != "info":
                    data = packet_split
                    packet_process_length = data.len()
                else:
                    return await response_error("Request type error")
            else:
                packet_process_length += packet_split.len()
                content += packet_split
                if packet_process_length < length:
                    content += "\n"
                    packet_process_length += 1
                elif packet_process_length == length:
                    response = await process_content(length, type, content)
                    length = 0
                    type = "null"
                    return response
                else:
                    return await response_error("Request length error")
    
                    
async def process_content(length, type, content):
    content_split = content.splitlines()
    for content_instrument in content_split:
        content_instrumente_split = content_instrument.rstrip("\t")
        instrument_id = "null"
        for data in content_instrumente_split:
            if instrument_id == "null":
                instrument_id = int(data)
            else:
                if instrument_id == 11:
                    return await process_function_generator(type, data)
                elif instrument_id == 12:
                    return await process_power_supply(type, data)
                elif instrument_id == 21:
                    return await process_oscilloscope(type, data)
                elif instrument_id == 22:
                    return await process_dmm(type, data)
                elif instrument_id == 41:
                    return await process_circuit_builder(type, data)
                elif instrument_id == 42:
                    return await process_gpio(type, data)
                elif instrument_id == 44:
                    return await process_circuit_switch(type, data)
                elif instrument_id == 45:
                    return await process_potenciometer(type, data)
                elif instrument_id == 46:
                    return await process_sensor(type, data)
                elif instrument_id == 47:
                    return await process_raspberry_pi(type, data)
                else:
                    return await response_error("Request instrument id error")


async def response_error(message):
    error = "\nerror\n" + message
    return str(error.len()) + error

async def getmeasurement(measurementId):
    if measurementId == 1012:
        return "ac estimate"
    elif measurementId == 1003:
        return "area"
    elif measurementId == 1016:
        return "average frequency"
    elif  measurementId == 1015:
        return "average period"
    elif measurementId == 1004: 
        return "cycle area"
    elif measurementId == 1013:
        return "dc estimate"
    elif measurementId == 1:
        return "fall time"
    elif measurementId == 1011:
        return "falling slew rate"
    elif measurementId == 1009:
        return "ftt amplitude"
    elif measurementId == 1008:
        return "ftt frequency"
    elif measurementId == 2:
        return "frequency"
    elif measurementId == 1005:
        return "integral"
    elif measurementId == 13:
        return "negative duty cycle"
    elif measurementId == 11:
        return "negative width"
    elif measurementId == 4000:
        return "none"
    elif measurementId == 18:
        return "overshoot"
    elif measurementId == 3:
        return "period"
    elif measurementId == 1018:
        return "phase delay"
    elif measurementId == 14:
        return "positive duty cycle"
    elif measurementId == 12:
        return "positive width"
    elif measurementId == 19:
        return "preshoot"
    elif measurementId == 0:
        return "rise time"
    elif measurementId == 1010:
        return "rising slew rate"
    elif measurementId == 1014:
        return "time delay"
    elif measurementId == 15:
        return "voltage amplitude"
    elif measurementId == 10:
        return "voltage average"
    elif measurementId == 1006:
        return "voltage base"
    elif measurementId == 1017:
        return "voltage base to top"
    elif measurementId == 17:
        return "voltage cycle average"
    elif measurementId == 16:
        return "voltage cycle rms"
    elif measurementId == 8:
        return "voltage high"
    elif measurementId == 9:
        return "voltage low"
    elif measurementId == 6:
        return "voltage max"
    elif measurementId == 7:
        return "voltage min"
    elif measurementId == 5:
        return "voltage peak to peak"
    elif measurementId == 4:
        return "voltage rms"
    elif measurementId == 1007:
        return "voltage top"
    else:
        return -1

async def process_oscilloscope(type, data):
    
    oscilloscopeHandler = Oscilloscope()
    channel1 = Channel()
    channel2 = Channel()
    data_split = data.split()
    if data_split[0] == "0" or data_split[0] == "1" or data_split[0] == "2":
        function = int(data_split[0])
    else:
        return await response_error("Request oscilloscope function error")
    if function == 0: # funcion Setup
        if data_split[1] == "0":
            oscilloscopeHandler.Autoscale = False
        elif data_split[1] == "1":
            oscilloscopeHandler.Autoscale = True
        else:
            return await response_error("Request oscilloscope autoscale option error")  
        try:
            oscilloscopeHandler.SampleRate = float(data_split[2])
        except:
            return await response_error("Request oscilloscope sample rate error")
        try:
            oscilloscopeHandler.RefPosition = int(data_split[3])
        except:
            return await response_error("Request oscilloscope horizontal reference position error")
        try:
            oscilloscopeHandler.RecordLength = int(data_split[4])
        except:
            return await response_error("Request oscilloscope record length error")
        if data_split[5] == "0":
            channel1.EnableChannel = False
        elif data_split[5] == "1":
            channel1.EnableChannel = True
        else:
            return await response_error("Request oscilloscope channel 1 enable error")
        if data_split[6] == "0":
            channel1.VerticalCoupling = "ac"
        elif data_split[6] == "1":
            channel1.VerticalCoupling = "dc"
        elif data_split[6] == "2":
            channel1.VerticalCoupling = "gnd"
        else:
            return await response_error("Request oscilloscope channel 1 coupling error")
        try:
            channel1.VerticalRange = float(data_split[7])
        except:
            return await response_error("Request oscilloscope channel 1 vertical range error")
        try:
            channel1.ProbeAttenuation = float(data_split[8])
        except:
            return await response_error("Request oscilloscope channel 1 probe attenuation error")
        oscilloscopeHandler.Channels[0] = channel1
        if data_split[9] == "0":
            channel2.EnableChannel = False
        elif data_split[9] == "1":
            channel2.EnableChannel = True
        else:
            return await response_error("Request oscilloscope channel 2 enable error")
        if data_split[10] == "0":
            channel2.VerticalCoupling = "ac"
        elif data_split[10] == "1":
            channel2.VerticalCoupling = "dc"
        elif data_split[10] == "2":
            channel2.VerticalCoupling = "gnd"
        else:
            return await response_error("Request oscilloscope channel 2 coupling error")
        try:
            channel2.VerticalRange = float(data_split[11])
        except:
            return await response_error("Request oscilloscope channel 2 vertical range error")
        try:
            channel2.ProbeAttenuation = float(data_split[12])
        except:
            return await response_error("Request oscilloscope channel 2 probe attenuation error")
        oscilloscopeHandler.Channels[1] = channel2
        if data_split[13] == "0":
            oscilloscopeHandler.TriggerSource = "Channel1"
        elif data_split[13] == "1":
            oscilloscopeHandler.TriggerSource = "Channel2"
        elif data_split[13] == "2":
            oscilloscopeHandler.TriggerSource = "Inmediate"
        elif data_split[13] == "3":
            oscilloscopeHandler.TriggerSource = "External_trigger"
        else:
            return await response_error("Request oscilloscope trigger source error")       

        if data_split[14] == "0":
            oscilloscopeHandler.TriggerSlope = "Positive"
        elif data_split[14] == "1":
            oscilloscopeHandler.TriggerSlope = "Negative"
        else:
            return await response_error("Request oscilloscope trigger slope error")
        try:
            oscilloscopeHandler.TriggerLevel = float(data_split[15])
        except:
            return await response_error("Request oscilloscope trigger level error")
        try:
            oscilloscopeHandler.TriggerHoldoff = float(data_split[16])
        except:
            return await response_error("Request oscilloscope trigger holdoff error")
        try:
            oscilloscopeHandler.TriggerDelay = float(data_split[17])
        except:
            return await response_error("Request oscilloscope trigger delay error")
        if data_split[18] == "0":
            channel2.EnableChannel = "Normal"
        elif data_split[18] == "1":
            channel2.EnableChannel = "Auto"
        elif data_split[18] == "2":
            channel2.EnableChannel = "Auto level"
        else:
            return await response_error("Request oscilloscope channel 2 coupling error")
        try:
            oscilloscopeHandler.TriggerTimeout = float(data_split[19])
        except:
            return await response_error("Request oscilloscope trigger timeout error")
        if data_split[20] == "0":
            oscilloscopeHandler.Measurement1Channel  = 0
        elif data_split[20] == "1":
            oscilloscopeHandler.Measurement1Channel  = 1
        else:
            return await response_error("Request oscilloscope measurement 1 channel error")
        try:
            oscilloscopeHandler.Measurement1Selection = await getmeasurement(int(data_split[21]))
            if oscilloscopeHandler.Measurement1Selection == -1:
                return await response_error("Request oscilloscope measurement 1 selection error")    
        except:
            return await response_error("Request oscilloscope measurement 1 selection error")
        if data_split[22] == "0":
            oscilloscopeHandler.Measurement2Channel  = 0
        elif data_split[22] == "1":
            oscilloscopeHandler.Measurement2Channel  = 1
        else:
            return await response_error("Request oscilloscope measurement 2 channel error")
        try:
            oscilloscopeHandler.Measurement2Selection = await getmeasurement(int(data_split[23]))
            if oscilloscopeHandler.Measurement2Selection == -1:
                return await response_error("Request oscilloscope measurement 2 selection error")    
        except:
            return await response_error("Request oscilloscope measurement 2 selection error")
        if data_split[24] == "0":
            oscilloscopeHandler.Measurement3Channel  = 0
        elif data_split[24] == "1":
            oscilloscopeHandler.Measurement3Channel  = 1
        else:
            return await response_error("Request oscilloscope measurement 3 channel error")
        try:
            oscilloscopeHandler.Measurement3Selection = await getmeasurement(int(data_split[25]))
            if oscilloscopeHandler.Measurement3Selection == -1:
                return await response_error("Request oscilloscope measurement 3 selection error")    
        except:
            return await response_error("Request oscilloscope measurement 3 selection error")
        return oscilloscopeHandler.setup()
    elif function == 1 or function == 2: # funcion Fetch or Fetch Data
        return oscilloscopeHandler.run()
    else:
        return await response_error("Request oscilloscope function error")
