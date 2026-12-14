# 四足导航 · 团队动态 / Quadruped navigation · Team update

2026-12-14

## 中文

### 四足机器人在四种仿真地形中均抵达终点

CJH 的四足导航在四种 Gazebo 仿真场景中抵达终点，先后验证了平地绕沟、带横沟的楼梯上行、圆柱阵穿行和户外绕障。

![模拟侵蚀地形的俯视图，蓝绿色轨迹从左向右绕过两处开口并到达终点，黄色线表示参考路线](../assets/navigation-erosion-2026-12-14.webp)

*户外仿真路线。蓝绿色是机器人里程计轨迹，黄色是给定的参考路线。*

- **平地连续横沟** 机器人通过有三道连续横沟的通道，32.44 秒到达终点。
- **横沟楼梯上行** 三组设置各测 3 次，9 次均通过楼梯上的三道横沟并到达终点。最快一组的到达时间中位数为 32.18 秒。
- **均匀圆柱阵** 机器人穿过分布规则的圆柱障碍并抵达终点，用时 49.78 秒。
- **户外侵蚀地形** 机器人从一处侵蚀坑和一处弧形冲沟侧边绕行，53.58 秒到达终点。

四种场景均在 Gazebo 中使用给定参考路线。平地横沟、圆柱阵和户外侵蚀地形各列出一次有效运行，楼梯列出同一路线的九次复测。所列用时均为仿真时间。

## English

### Quadruped reaches its goal on four simulated terrains

CJH’s quadruped reached its goal in four Gazebo scenarios, bypassing trenches on flat ground, climbing trenched stairs, navigating a cylinder array, and detouring around outdoor hazards.

![Simulated erosion terrain viewed from above, with a teal trajectory bypassing both openings and reaching the goal, and a yellow reference route](../assets/navigation-erosion-2026-12-14.webp)

*Outdoor simulation route. Teal shows the robot’s odometry trace. Yellow shows the supplied reference route.*

- **Successive trenches on flat ground** The quadruped navigated a corridor with three successive trenches and reached the goal in 32.44 seconds.
- **Stairs interrupted by trenches** Three configurations ran three times each. All nine runs crossed the three stair trenches and reached the goal. The fastest configuration had a median completion time of 32.18 seconds.
- **Regular cylinder array** The quadruped navigated through the regularly spaced obstacles and reached the goal in 49.78 seconds.
- **Eroded outdoor terrain** The quadruped skirted an erosion pit and a curved gully and reached the goal in 53.58 seconds.

All four Gazebo scenarios used supplied reference routes. The flat trenches, cylinder array, and outdoor terrain each report one valid run. The stairs report nine repeat runs on the same route. All durations use simulation time.
