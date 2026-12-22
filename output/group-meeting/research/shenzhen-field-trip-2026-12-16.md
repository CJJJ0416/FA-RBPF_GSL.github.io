# 本组走访深知未来、璇玑动力，调研智能巡检技术

2026-12-22 · 实地调研

12 月 16 日，本组成员随香港科技大学（广州）红鸟硕士项目（RBM）师生赴深圳，走访深知未来和璇玑动力，了解弱光全彩成像与四足机器人巡检技术。面对一排外形相近的阀门，机器人夜间要拍下哪些细节，才能帮接班人找准复查位置？

![璇玑动力的演示屏上，一台轮足机器人面向一排外形相近的阀门和管线](../assets/shenzhen-valves-2026-12-16.webp)

*璇玑动力展示的园区巡检案例中，轮足机器人面前是一排外形相近的阀门。*

## 弱光下的设备细节

上午，深知未来（DeepThink）介绍了“知影 AI ISP”如何利用神经网络为弱光图像降噪，并通过多帧融合还原暗处的色彩和细节。夜间巡检时，一张近照能帮接班人员核对阀门编号。镜头稍稍拉远，还能看出这只阀门接在哪根管线上。

## 四足机器人如何巡查园区

下午，璇玑动力（ASTRALL Dynamics）展示了四足机器人登上钢梯、沿管线巡查的园区案例。机器人可根据任务搭载不同设备。双光云台能拍下仪表读数和红外热像，声纹相机用来查找异响，气体传感器则测量沿途的气体浓度。

![深知未来的演示文稿左侧展示传统图像处理流程，右侧展示成像算法如何部署到设备上](../assets/shenzhen-imaging-2026-12-16.webp)

*深知未来介绍神经网络如何参与图像处理，以及成像算法如何在设备上运行。*

![璇玑动力的演示文稿列出四足机器人可搭载的双光云台、声纹相机和气体传感器](../assets/shenzhen-sensors-2026-12-16.webp)

*璇玑动力展示了仪表识别、红外测温和气体浓度检测等巡检任务。*

## 第三只阀门从哪头数？

假如巡检记录只写着“第三只阀门附近气体浓度偏高”，接班人从管线另一端数起，就可能找到另一只阀门。即使找对了采样点，泄漏源的位置仍需进一步确认。

本组的交接方案将采样时间、气体读数和设备照片关联到地图上的采样点，另行标出疑似气源区域。接班人员可以对照照片里的阀门编号和管线走向，判断应该到哪里复查。

本组拟用 5 个受控案例检验交接效果，希望接班人员至少有 4 次能在打开记录后 2 分钟内指出正确的复查点，并给出与巡检日志相符的依据。

*参访现场照片中的演示资料分别来自深知未来和璇玑动力。*

[巡检交接示意图](../major/index.html#prototype) · [交接试验目标](../major/index.html#metrics)

---

# Our team visits DeepThink and ASTRALL Dynamics in Shenzhen

2026-12-22 · Field research

On 16 December, our team joined a Red Bird MPhil (RBM) field trip from HKUST(GZ) to Shenzhen to explore low-light colour imaging and the use of quadruped robots in industrial inspections. When a robot passes a row of nearly identical valves at night, what should it photograph to help the next shift find the right spot to recheck?

![A slide from ASTRALL Dynamics shows a wheeled quadruped facing a row of similar valves and pipes](../assets/shenzhen-valves-2026-12-16.webp)

*ASTRALL Dynamics showed a wheeled quadruped next to a row of nearly identical valves at an industrial site.*

## Equipment details in low light

In the morning, DeepThink explained how its AI image signal processor uses neural networks to reduce noise and combines multiple frames to recover colour and detail in dark areas. On a night inspection, a close-up can help the next inspector read a valve tag. A wider view can show which pipe the valve connects to.

## Following the pipework

In the afternoon, ASTRALL Dynamics showed examples of quadruped robots climbing steel stairs and inspecting pipework at industrial sites. The robots can carry different instruments for each task. A dual camera unit captures gauge readings and thermal images, an acoustic camera helps locate unusual sounds, and a gas sensor measures concentrations along the route.

![DeepThink slide showing conventional image processing on the left and how imaging algorithms run on devices on the right](../assets/shenzhen-imaging-2026-12-16.webp)

*DeepThink explained how neural networks process images and how the algorithms run on the device.*

![ASTRALL Dynamics slide showing a quadruped, a visible and thermal camera unit, an acoustic camera and a gas sensor](../assets/shenzhen-sensors-2026-12-16.webp)

*ASTRALL Dynamics illustrated how robots can read gauges, measure temperatures and detect changes in gas concentration.*

## The third valve from which end?

Suppose a log says “elevated gas reading near the third valve.” An inspector counting from the other end of the row could pick a different valve. Even if the inspector finds the sampling point, the source of the gas still needs to be confirmed.

Our proposed handover record links the time, gas reading and equipment photos to each sampling point on a map. It marks the suspected source area separately. The next inspector can use the valve tag and the layout of nearby pipes to work out where to check again.

We plan to test the handover in five controlled cases. Can the next inspector identify the right spot to recheck and cite an observation that matches the log within two minutes of opening the record? Our target is for inspectors to do so in at least four cases.

*The photographs show slides presented by DeepThink and ASTRALL Dynamics during the visit.*

[Handover concept](../major/index.en.html#prototype) · [Trial targets](../major/index.en.html#metrics)
