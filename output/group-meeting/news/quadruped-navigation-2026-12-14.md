# 四足导航 · 团队动态 / Quadruped navigation · Team update

2026-12-14

## 中文

### 绕过侵蚀坑和冲沟，四足机器人在仿真中抵达终点

CJH 的四足导航近期在户外起伏地形和带横沟的楼梯上完成新一轮 Gazebo 仿真。

![模拟侵蚀地形的俯视图，蓝绿色轨迹从左向右绕过两处开口并到达终点，黄色线表示参考路线](../assets/navigation-erosion-2026-12-14.webp)

*户外仿真路线。蓝绿色是机器人里程计轨迹，黄色是给定的参考路线。*

- **户外绕行** 机器人绕过一处侵蚀坑和一处弧形冲沟，经过近路线岩石区域，实际轨迹从两个开口的侧边通过，用时 53.58 秒到达终点。
- **楼梯通过** 三组设置各跑 3 次。9 次都越过楼梯上的三处横沟并到达终点，最快一组的到达时间中位数为 32.18 秒。
- **试验条件** 户外结果来自一次仿真，楼梯结果来自同一条仿真路线的重复测试。两项试验均使用给定的参考路线。

## English

### Quadruped reaches its goal after skirting a pit and gully in simulation

CJH’s quadruped navigation project completed a new round of Gazebo tests on uneven outdoor terrain and stairs interrupted by trenches.

![Simulated erosion terrain viewed from above, with a teal trajectory bypassing both openings and reaching the goal, and a yellow reference route](../assets/navigation-erosion-2026-12-14.webp)

*Outdoor simulation route. Teal shows the robot’s odometry trace. Yellow shows the supplied reference route.*

- **Outdoor detour** The quadruped passed a rock-strewn section and skirted an erosion pit and a curved gully. It reached the goal in 53.58 seconds.
- **Stair traversal** Each of three configurations ran three times. All nine runs crossed all three trenches and reached the goal. The fastest configuration had a median completion time of 32.18 seconds.
- **Test conditions** The outdoor result comes from a single simulation run. The stair results come from repeated runs on one simulated route. Both tests used a supplied reference route.
