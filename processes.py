import csv

import cv2
import numpy as np


class Process:
    def __init__(self,**kwargs):
        pass

    def process(self,frame,**kwargs):
        pass

    def finalize(self,**kwargs):
        pass

class AvgProcess(Process):
    def __init__(self,**kwargs):
        self.avg = None
        self.count = 0


    def process(self,frame,**kwargs):
        if self.avg is None:
            self.avg = frame.astype(np.int64)
        else:
            self.avg += frame
        self.count += 1

    def finalize(self,**kwargs):
        cv2.imwrite("log_avg.png", (self.avg/self.count).astype(np.uint8))

class ForeGround(Process):
    def __init__(self,**kwargs):
        self.mask = cv2.imread(kwargs["mask"])
        self.foreground = 64

    def process(self,frame,**kwargs):
        mask = self.mask-frame

        mask = 255 - mask.sum(axis=-1,keepdims=True)/3

        return np.concatenate((frame,mask),axis=-1)

class PipeLine(Process):
    def __init__(self,pipeline,processes,skip =0 ,**kwargs):
        self.pipeline = map(lambda config:self.prepare(config,processes,skip),pipeline)

        self.pipeline = list(filter(lambda x: x is not None,self.pipeline))

    def prepare(self,config,processes,skip):
        if skip  & config.get("skip",0):
            return None
        return processes[config["operator"]](**config.get("options",{})),config.get("input"),config.get("return")

    def process(self,frame,**kwargs):
        data = {"original":frame}
        for process,inp,ret in self.pipeline:
            if inp is not None:
                inp_dict = {n:data.get(d_n) for n,d_n in inp.items()}
                new_frame = process.process(**inp_dict,**kwargs)
            else:
                new_frame = process.process(frame,**kwargs)

            if ret is not None:
                data[ret] = new_frame
            else:
                data["frame"]  = new_frame
                frame = new_frame


    def finalize(self,**kwargs):
        for process,_,_ in self.pipeline:
            process.finalize(**kwargs)

class Logger(Process):
    def __init__(self,**kwargs):
        self.name = kwargs["name"]
        self.period = kwargs.get("period",1)
        self.counter = 0
    def process(self,frame,**kwargs):
        if self.counter % self.period == 0:
            cv2.imwrite(self.name,frame.astype(np.uint8))
        self.counter += 1
        return frame

class VideoLogger(Process):
    def __init__(self,**kwargs):
        self.name = kwargs["name"]
        self.writer = None

    def process(self,frame,**kwargs):
        if self.writer is None:
            self.writer = cv2.VideoWriter(self.name, cv2.VideoWriter_fourcc(*'XVID'), 20, (frame.shape[1],frame.shape[0]))

        frame = frame.astype(np.uint8)

        if len(frame.shape) == 2:
            f= cv2.cvtColor(frame,cv2.COLOR_GRAY2BGR)
        else:
            f = frame
        self.writer.write(f)

        return frame

    def finalize(self,**kwargs):
        if self.writer is not None:
            self.writer.release()

class ColorCut(Process):
    def __init__(self,**kwargs):
        self.color = np.array(kwargs["color"])

    def process(self,frame,**kwargs):
        return np.sum(255-np.abs(frame-self.color),axis=-1)/frame.shape[-1]

class HeightMap(Process):
    def process(self,frame,**kwargs):
        x = np.gradient(frame,1,axis=0) + 127
        y = np.gradient(frame,1,axis=1) + 127

        return np.stack([frame,x,y],axis=-1)


class CliffCut(Process):
    def __init__(self, color, gradient, **kwargs):
        super().__init__(**kwargs)
        self.color = color
        self.gradient = gradient

    def process(self,frame,**kwargs):
        body = np.sign(frame[:,:,0]-self.color)
        grad_1 = np.sign((frame[:,:,1]-127)**2+(frame[:, :, 2]-127)**2 - self.gradient**2)

        return 127*np.stack([body, grad_1, grad_1], axis=-1)+127

class HueSaturation(Process):
    def __init__(self, hue, multi, **kwargs):
        super().__init__(**kwargs)
        self.hue = hue/2
        self.multi = multi


    def process(self,frame,**kwargs):
        hls = cv2.cvtColor(frame,cv2.COLOR_BGR2HLS)

        hue_distance = (1/180)*np.minimum(np.abs(hls[:,:,0]-self.hue),180-np.abs(hls[:,:,0]-self.hue))
        return hls[:,:,2]*np.maximum(0,1 -self.multi*hue_distance)

class Threshold(Process):
    def __init__(self, threshold, **kwargs):
        self.threshold = threshold

    def process(self,frame,**kwargs):
        return np.where(frame>self.threshold,255,0)

class Blur(Process):
    def __init__(self, size=None, **kwargs):
        super().__init__()
        if type(size) == int:
            size = (size,size)
        self.size = size
    def process(self,frame,**kwargs):
        if frame.dtype != np.uint8:
            frame = frame.astype(np.uint8)

        return cv2.blur(frame,self.size)


class Circle(Process):
    def __init__(self, radius,params,distance, **kwargs):
        self.radius = radius
        self.params = params
        self.distance = distance

    def process(self,frame,original = None,**kwargs):
        frame = frame.astype(np.uint8,copy=False)
        if original is not None:
            output = original.copy()
        else:
            output = cv2.cvtColor(frame,cv2.COLOR_GRAY2BGR)
        # Detect circles
        circles = cv2.HoughCircles(
            frame,
            cv2.HOUGH_GRADIENT,
            dp=1,
            minDist=self.distance,
            param1=self.params[0],
            param2=self.params[1],
            minRadius=self.radius[0],
            maxRadius=self.radius[1],
        )
        if circles is not None:
            return circles[0,:]
        return []

class FilterCircle(Process):
    def process(self,frame,circles=[],**kwargs):
        data = filter(lambda c: frame[int(c[1]),int(c[0])] == 255,circles)

        return np.array(list(data))

class PaintCircles(Process):
    def __init__(self, center,border, **kwargs):
        super().__init__()
        self.center = center
        self.border = border

    def process(self,frame,circles=[],**kwargs):
        circles = np.around(circles).astype(np.uint16,copy=False)
        for i in circles:
            # draw the outer circle
            cv2.circle(frame, (i[0], i[1]), i[2], self.border, 2)
            # draw the center of the circle
            cv2.circle(frame, (i[0], i[1]), 0, self.center, 3)
        return frame

class Connect(Process):
    def __init__(self, radius, **kwargs):
        self.radius_sqr = radius**2
        self.circles = []

    def process(self,frame,circles=[],**kwargs):
        connections = []
        for circle in circles:
            for last_circle in self.circles:
                d = (last_circle-circle)[0:2]
                d = np.sum(d**2)
                if d > self.radius_sqr:
                    continue
                connections.append( np.array([last_circle, circle]))
                #cv2.line(frame,last_circle[0:2],circle[0:2],(255,0,0),2)
        self.circles = circles
        return connections

class PaintLine(Process):

    def __init__(self, color, **kwargs):
        super().__init__()
        self.color = color

    def process(self, frame, connection=[], **kwargs):
        connection = np.uint16(np.around(connection))
        for con in connection:
            cv2.line(frame, con[0,0:2], con[1,0:2], self.color, 2)
        return frame


class Light(Process):
    def process(self,frame,mask=None,**kwargs):
        l = cv2.cvtColor(frame, cv2.COLOR_BGR2HLS)[:,:,1].astype(np.uint16)
        if mask is not None:
            return (l*mask//256).astype(np.uint8)
        else:
            return l.astype(np.uint8)

class LocalMax(Process):
    def process(self,frame,**kwargs):
        maxi = cv2.dilate(frame,np.ones((12,12)))

        print(maxi.max(),maxi.min())

        return np.where(maxi==frame,frame,0)

class Erode(Process):
    def __init__(self,size):
        self.kernel = np.ones((size,size),np.uint8)
    def process(self,frame,**kwargs):
        return cv2.erode(frame,self.kernel,iterations=1)

class NoOP(Process):
    def process(self,frame,**kwargs):
        return frame

PROCESS = {
    "none":Process,
    "avg":AvgProcess,
    "fore":ForeGround,
    "pipe":PipeLine,
    "log":Logger,
    "color":ColorCut,
    "hmap":HeightMap,
    "cliff":CliffCut,
    "hs":HueSaturation,
    "circle":Circle,
    "threshold":Threshold,
    "video":VideoLogger,
    "blur":Blur,
    "light":Light,
    "paint circle":PaintCircles,
    "paint line":PaintLine,
    "connect":Connect,
    "local max":LocalMax,
    "filter":FilterCircle,
    "erode":Erode,
    "set":NoOP,
}