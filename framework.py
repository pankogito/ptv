import asyncio
import time

import circles
import logger
import loader
import processes
import yaml


def remap(keys_dict,values_dict):
    return {key:values_dict.get(value) for key, value in keys_dict.items()}

def wrap(func,input_dict,output_key):
    def _inner(data):
        output = func(**data|remap(input_dict,data))
        if output is not None:
            data[output_key] = output
            return data
        return None

    return _inner

def process_from_config(config,processes,skip):
    if skip & config.get("skip", 0):
        return None
    process = processes[config["operator"]](**config.get("options", {}))
    process.process = wrap(
        process.process,
        config.get("input",{}),
        config.get("return","frame")
    )
    return process


async def execute(op,data,index):
    op_data = data[index]

    if op_data is None:
        return None

    return op(op_data)

async def main_routine(op_list):
    index = 0
    data = [{"index":0}]+[None] * (len(op_list)-1)


    finish = None
    while True:
        data = await asyncio.gather(*[execute(op,data,i) for i,op in enumerate(op_list)])

        if data[0] is None:
            if finish is None:
                finish = index+len(op_list)
            elif index >= finish:
                break


        index += 1
        data.pop(-1)
        data.insert(0,{"index":index})


        if index % 20 == 0:
            print(index//20,"->", time.time() - start_time)


start_time = time.time()

config = yaml.safe_load(open('config-circles.yaml'))

process_dict = processes.PROCESS | loader.PROCESS | logger.PROCESS | circles.PROCESS

processes = [process_from_config(conf,process_dict,0) for conf in config["pipeline"]]

asyncio.run(main_routine([p.process for p in processes]))

for p in processes: p.finalize()