from collections import defaultdict
import random
from datetime import datetime,timedelta
from operator import truediv
cur_time=datetime.now()

kengeri_lake_boundary = [
    {"lat": 12.9183159, "lon": 77.4906387},
    {"lat": 12.9185313, "lon": 77.4904869},
    {"lat": 12.9185826, "lon": 77.4903919},
    {"lat": 12.9185930, "lon": 77.4902793},
    {"lat": 12.9185251, "lon": 77.4901720},
    {"lat": 12.9184268, "lon": 77.4899021},
    {"lat": 12.9184205, "lon": 77.4895765},
    {"lat": 12.9184780, "lon": 77.4894585},
    {"lat": 12.9184519, "lon": 77.4893137},
    {"lat": 12.9183787, "lon": 77.4892439},
    {"lat": 12.9182647, "lon": 77.4891350},
    {"lat": 12.9181904, "lon": 77.4890562},
    {"lat": 12.9180973, "lon": 77.4889258},
    {"lat": 12.9179447, "lon": 77.4888523},
    {"lat": 12.9178558, "lon": 77.4887987},
    {"lat": 12.9177209, "lon": 77.4887166},
    {"lat": 12.9176634, "lon": 77.4886147},
    {"lat": 12.9176362, "lon": 77.4885090},
    {"lat": 12.9176163, "lon": 77.4884162},
    {"lat": 12.9176414, "lon": 77.4880423},
    {"lat": 12.9174898, "lon": 77.4876292},
    {"lat": 12.9174281, "lon": 77.4875096},
    {"lat": 12.9172806, "lon": 77.4873825},
    {"lat": 12.9171395, "lon": 77.4872537},
    {"lat": 12.9171133, "lon": 77.4871679},
    {"lat": 12.9171604, "lon": 77.4870284},
    {"lat": 12.9171447, "lon": 77.4869211},
    {"lat": 12.9171185, "lon": 77.4867924},
    {"lat": 12.9170506, "lon": 77.4867441},
    {"lat": 12.9169408, "lon": 77.4866475},
    {"lat": 12.9158114, "lon": 77.4862720},
    {"lat": 12.9148284, "lon": 77.4859984},
    {"lat": 12.9141643, "lon": 77.4858000},
    {"lat": 12.9139081, "lon": 77.4856551},
    {"lat": 12.9138192, "lon": 77.4855907},
    {"lat": 12.9137094, "lon": 77.4855425},
    {"lat": 12.9135954, "lon": 77.4855462},
    {"lat": 12.9135432, "lon": 77.4856481},
    {"lat": 12.9135578, "lon": 77.4857678},
    {"lat": 12.9136990, "lon": 77.4859609},
    {"lat": 12.9142584, "lon": 77.4864008},
    {"lat": 12.9147447, "lon": 77.4868460},
    {"lat": 12.9153251, "lon": 77.4873664},
    {"lat": 12.9155970, "lon": 77.4876346},
    {"lat": 12.9158114, "lon": 77.4878974},
    {"lat": 12.9160425, "lon": 77.4883894},
    {"lat": 12.9162982, "lon": 77.4888008},
    {"lat": 12.9167682, "lon": 77.4896248},
    {"lat": 12.9169721, "lon": 77.4898340},
    {"lat": 12.9174793, "lon": 77.4903383},
    {"lat": 12.9179342, "lon": 77.4906762},
    {"lat": 12.9181172, "lon": 77.4907352},
    {"lat": 12.9182072, "lon": 77.4907068},
    {"lat": 12.9183159, "lon": 77.4906387},  # closing point
]
#to calculate the max and min coordinates of the lake to form like a rectangle(not accurate)
la=[point["lat"] for point in kengeri_lake_boundary]
lg=[point["lon"] for point in kengeri_lake_boundary]
min_lat=min(la)
max_lat=max(la)
min_lon=min(lg)
max_lon=max(lg)
#this moves around the river in a zig-zag manner more efficient than a normal thingi which moves from top to bottom
valid_grid_points=[]
step=0.00008#min moveement of coordinate lattices(0.00003 very small and 0.0001 underfit
cur_lat=min_lat
ltr=True
def inside(point,polygon):
    x=point[1]
    y=point[0]
    ins=False
    n=len(polygon)
    j=n-1
    for i in range(n):
        xi=polygon[i]["lon"]
        yi=polygon[i]["lat"]
        xj=polygon[j]["lon"]
        yj=polygon[j]["lat"]
        intersect = ((yi > y) != (yj > y)) and \
                    (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi)
        #little complex need to understand once
        if intersect:
            ins=not ins
        j=i
    return ins
while cur_lat<=max_lat:
    if(ltr):
        cur_lon=min_lon
        while cur_lon<=max_lon:
            point = (cur_lat, cur_lon)
            if inside(point, kengeri_lake_boundary):
                valid_grid_points.append(point)
            cur_lon+=step
    else:
        cur_lon=max_lon
        while cur_lon>=min_lon:
            point=(cur_lat,cur_lon)
            if inside(point, kengeri_lake_boundary):
                valid_grid_points.append(point)
            cur_lon-=step
    # if(ltr):
    #     ltr=False
    # else:
    #     ltr=True
    ltr=not ltr
    cur_lat+=step
print("Total points - ",len(valid_grid_points))
print(valid_grid_points[:5])
#to store sensor data
sensor_data=[]
hotspots=[(12.9165, 77.4885),
    (12.9178, 77.4898)]
def near_hotspot(point):
    for i in hotspots:
        if(abs(point[0] - i[0]) < 0.0003 and abs(point[1] - i[1]) < 0.0003):
            return True
    return False
def sensor_value_generator(point):
    lat,lon=point
    #these are the normal values according to who
    ph = random.uniform(6.8, 7.5)
    turbidity = random.uniform(1, 5)
    tds = random.uniform(200, 400)
    watertemp = random.uniform(22, 28)
    ambitemp = random.uniform(25, 33)
    humidity = random.uniform(50, 75)
    gasCO = random.uniform(1, 6)
    gasCH4 = random.uniform(100, 800)

    #seperate data for hotspots
    if near_hotspot(point):
        ph = random.uniform(4.5, 6.0)
        turbidity = random.uniform(30, 60)
        tds = random.uniform(800, 1200)
        watertemp = random.uniform(32, 38)
        ambitemp = random.uniform(36, 42)
        humidity = random.uniform(85, 95)
        gasCO = random.uniform(20, 50)
        gasCH4 = random.uniform(1500, 6000)
    return ph,turbidity,tds,watertemp,ambitemp,humidity,gasCO,gasCH4

#check for point being hospot
def is_hotspot(ph,turbidity,tds,watertemp,ambitemp,humidity,gasCO,gasCH4):
    if ph < 6.0 or ph > 9.0:
        return True
    if turbidity > 25:
        return True
    if tds > 1000:
        return True
    if watertemp > 35:
        return True
    if ambitemp > 40:
        return True
    if humidity > 90:
        return True
    if gasCO > 35:
        return True
    if gasCH4 > 5000:
        return True
    return False
for i in range(len(valid_grid_points)):
    point=(valid_grid_points[i][0],valid_grid_points[i][1])
    ph,turbidity,tds,watertemp,ambitemp,humidity,gasCO,gasCH4=sensor_value_generator(point)
    ishotspot=is_hotspot(ph,turbidity,tds,watertemp,ambitemp,humidity,gasCO,gasCH4)
    sensor_data.append({"timestamp":cur_time,
                        "latitude":point[0],
                        "longitude":point[1],
                        "ph":ph,
                        "turbidity":turbidity,
                        "tds":tds,
                        "watertemp":watertemp,
                        "ambitemp":ambitemp,
                        "humidity":humidity,
                        "gasCO":gasCO,
                        "gasCH4":gasCH4,
                        "hotspot":ishotspot})
    cur_time += timedelta(seconds=5)
print("Total readings:", len(sensor_data))
print("Hotspots:", sum(1 for x in sensor_data if x["hotspot"]))
print(sensor_data[:3])