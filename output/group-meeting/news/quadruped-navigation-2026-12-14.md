# 四足导航 · 团队动态 / Quadruped navigation · Team update

2026-12-14

## 中文

### 四足导航迎来新进展！本组复杂地形仿真测试取得可喜成果

在 Gazebo 仿真中，四足机器人沿给定的参考路线完成了四项导航任务。它绕过平地上的连续横沟，登上带横沟的楼梯，穿过圆柱阵，并在户外地形中绕开侵蚀坑和冲沟。

动图从场景概览切换到加速后的仿真实录，白圈标出机器人。点按可单独打开动图。

#### 平地连续横沟

![平地横沟仿真动图，白圈标出四足机器人，机器人沿通道绕过连续横沟](../assets/navigation-trenches-demo-2026-12-14.gif)

机器人通过有三道连续横沟的通道，32.44 秒到达终点。

#### 横沟楼梯上行

![楼梯仿真动图，白圈内的四足机器人沿带横沟的楼梯向上行进](../assets/navigation-stairs-demo-2026-12-14.gif)

三组设置各测 3 次，9 次均通过楼梯上的三道横沟并到达终点。最快一组的到达时间中位数为 32.18 秒。

#### 均匀圆柱阵

![圆柱阵仿真动图，白圈内的四足机器人从排列成阵的圆柱之间穿过](../assets/navigation-cylinders-demo-2026-12-14.gif)

机器人穿过分布规则的圆柱障碍并抵达终点，用时 49.78 秒。

#### 户外侵蚀地形

![户外地形仿真动图，白圈内的四足机器人绕过侵蚀坑和弧形冲沟](../assets/navigation-erosion-demo-2026-12-14.gif)

机器人从一处侵蚀坑和一处弧形冲沟侧边绕行，53.58 秒到达终点。

四种场景均在 Gazebo 中使用给定参考路线。平地横沟、圆柱阵和户外侵蚀地形各列出一次有效运行，楼梯列出同一路线的九次复测。所列用时均为仿真时间。

## English

### Our team makes strides in quadruped navigation on challenging simulated terrain

The quadruped reached its goal on four routes in Gazebo, each with a supplied reference path. It skirted trenches on level ground, climbed stairs interrupted by trenches, passed between rows of cylinders and detoured around an erosion pit and a gully.

Each GIF starts with a terrain overview and then shows the simulation run at increased speed. The white circle marks the robot. Select a GIF to open it on its own.

#### Successive trenches on flat ground

![Flat-ground simulation clip with the quadruped circled in white as it bypasses successive trenches](../assets/navigation-trenches-demo-2026-12-14.gif)

The quadruped navigated a corridor with three successive trenches and reached the goal in 32.44 seconds.

#### Stairs interrupted by trenches

![Stair simulation clip with the quadruped circled in white as it climbs the stairs interrupted by trenches](../assets/navigation-stairs-demo-2026-12-14.gif)

Three configurations ran three times each. All nine runs crossed the three stair trenches and reached the goal. The fastest configuration had a median completion time of 32.18 seconds.

#### Regular cylinder array

![Cylinder-array simulation clip with the quadruped circled in white as it moves between the cylinders](../assets/navigation-cylinders-demo-2026-12-14.gif)

The quadruped navigated through the regularly spaced obstacles and reached the goal in 49.78 seconds.

#### Eroded outdoor terrain

![Outdoor simulation clip with the quadruped circled in white as it skirts an erosion pit and a curved gully](../assets/navigation-erosion-demo-2026-12-14.gif)

The quadruped skirted an erosion pit and a curved gully and reached the goal in 53.58 seconds.

All four Gazebo scenarios used supplied reference routes. The flat trenches, cylinder array, and outdoor terrain each report one valid run. The stairs report nine repeat runs on the same route. All durations use simulation time.
