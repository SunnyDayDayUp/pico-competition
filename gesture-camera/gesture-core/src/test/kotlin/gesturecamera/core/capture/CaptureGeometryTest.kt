package gesturecamera.core.capture

import gesturecamera.recognition.HandJoints
import gesturecamera.recognition.HeadPose
import gesturecamera.recognition.ShapeFrame
import gesturecamera.recognition.ShapeKind
import gesturecamera.recognition.Vec3
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class CaptureGeometryTest {
    private val k = CameraIntrinsics(fx = 1000f, fy = 1000f, cx = 1624f, cy = 1232f, width = 3248, height = 2464)
    private val head = HeadPose.ORIGIN // eye at origin, looking down -Z
    private val atEye = CameraExtrinsics(offset = Vec3.ZERO, yawDeg = 0f, pitchDeg = 0f, rollDeg = 0f)

    /** Level frame facing the viewer at distance [d]. */
    private fun frame(w: Float = 0.4f, h: Float = 0.3f, d: Float = 1f, tiltDeg: Float = 0f, cx: Float = 0f): ShapeFrame {
        val a = Math.toRadians(tiltDeg.toDouble())
        val right = Vec3(cos(a).toFloat(), sin(a).toFloat(), 0f)
        val up = Vec3(-sin(a).toFloat(), cos(a).toFloat(), 0f)
        return ShapeFrame(Vec3(cx, 0f, -d), right, up, Vec3(0f, 0f, 1f), w, h, tiltDeg)
    }

    private fun near(expected: Float, actual: Float, tol: Float = 0.5f) = assertEquals(expected, actual, tol)

    @Test
    fun levelFrameProjectsToCentredRectangleAtNativeScale() {
        val p = CaptureGeometry.plan(frame(), ShapeKind.RECT, head, k, atEye, sceneDepthM = null)!!
        val (tl, tr, br, bl) = p.quad
        near(1624f - 200f, tl.first); near(1232f - 150f, tl.second) // top-left is up-left (v down)
        near(1624f + 200f, tr.first); near(1232f - 150f, tr.second)
        near(1624f + 200f, br.first); near(1232f + 150f, br.second)
        near(1624f - 200f, bl.first); near(1232f + 150f, bl.second)
        assertEquals(400, p.outWidth)
        assertEquals(300, p.outHeight)
        assertNull("rectangles are not masked", p.mask)
        assertEquals(1f, p.insideFraction, 1e-6f)
    }

    @Test
    fun tiltedFrameIsCroppedAlongItsOwnAxes() {
        val p = CaptureGeometry.plan(frame(tiltDeg = 30f), ShapeKind.RECT, head, k, atEye, null)!!
        val (tl, tr) = p.quad
        // Image v points down, so a counter-clockwise tilt shows as a negative image angle.
        val angle = Math.toDegrees(atan2((tr.second - tl.second).toDouble(), (tr.first - tl.first).toDouble()))
        assertEquals(-30.0, angle, 0.1)
        assertEquals(400f, hypot(tr.first - tl.first, tr.second - tl.second), 0.5f)
        // Output stays upright and keeps the frame's aspect.
        assertEquals(400, p.outWidth)
        assertEquals(300, p.outHeight)
    }

    @Test
    fun outputCornersAndCentreMapOntoTheProjectedFrame() {
        // Slanted frame (rotated about the vertical axis): perspective, not affine.
        val a = Math.toRadians(40.0)
        val f = ShapeFrame(
            center = Vec3(0.1f, 0.05f, -0.8f),
            right = Vec3(cos(a).toFloat(), 0f, -sin(a).toFloat()),
            up = Vec3(0f, 1f, 0f),
            normal = Vec3(sin(a).toFloat(), 0f, cos(a).toFloat()),
            width = 0.3f, height = 0.2f,
        )
        val p = CaptureGeometry.plan(f, ShapeKind.RECT, head, k, atEye, null)!!
        val m = CaptureGeometry.outputToImage(p)
        val w = p.outWidth.toFloat()
        val h = p.outHeight.toFloat()
        listOf(0f to 0f, w to 0f, w to h, 0f to h).zip(p.quad).forEach { (o, q) ->
            val (x, y) = CaptureGeometry.applyHomography(m, o.first, o.second)
            near(q.first, x, 0.05f); near(q.second, y, 0.05f)
        }
        val centre = CameraPose.of(head, atEye)!!.project(f.center, k)!!
        val (x, y) = CaptureGeometry.applyHomography(m, w / 2, h / 2)
        near(centre.first, x, 0.05f); near(centre.second, y, 0.05f)
        // Aspect is the frame's, not the foreshortened image's.
        assertEquals(1.5f, w / h, 0.01f)
    }

    @Test
    fun cameraOffsetCausesParallaxThatTheSceneDepthReduces() {
        val offset = CameraExtrinsics(offset = Vec3(-0.032f, 0f, 0f), yawDeg = 0f, pitchDeg = 0f, rollDeg = 0f)
        val literal = CaptureGeometry.plan(frame(), ShapeKind.RECT, head, k, offset, sceneDepthM = null)!!
        val far = CaptureGeometry.plan(frame(), ShapeKind.RECT, head, k, offset, sceneDepthM = 3f)!!
        fun centreU(p: CropPlan) = p.quad.map { it.first }.average().toFloat()
        // Camera 3.2 cm left of the eye sees a frame 1 m ahead 32 px right of centre ...
        near(1624f + 32f, centreU(literal))
        // ... but the scene behind it, 3 m away, only 32/3 px right of centre.
        near(1624f + 32f / 3f, centreU(far))
        assertEquals(3f, far.depthScale, 1e-4f)
        // Same angular size from the eye, so nearly the same pixel size.
        assertEquals(literal.outWidth.toFloat(), far.outWidth.toFloat(), 2f)
    }

    @Test
    fun sceneDepthChangesNothingWhenTheCameraIsAtTheEye() {
        val a = CaptureGeometry.plan(frame(), ShapeKind.RECT, head, k, atEye, null)!!
        val b = CaptureGeometry.plan(frame(), ShapeKind.RECT, head, k, atEye, 5f)!!
        a.quad.zip(b.quad).forEach { (p, q) -> near(p.first, q.first, 0.01f); near(p.second, q.second, 0.01f) }
    }

    @Test
    fun sceneDepthNeverPullsTheFrameCloser() {
        val p = CaptureGeometry.plan(frame(d = 2f), ShapeKind.RECT, head, k, atEye, sceneDepthM = 1f)!!
        assertEquals(1f, p.depthScale, 1e-6f)
    }

    @Test
    fun pitchedCameraSeesStraightAheadBelowCentre() {
        val up10 = CameraExtrinsics(offset = Vec3.ZERO, pitchDeg = 10f, yawDeg = 0f, rollDeg = 0f)
        val cam = CameraPose.of(head, up10)!!
        val (u, v) = cam.project(Vec3(0f, 0f, -2f), k)!!
        near(1624f, u)
        near(1232f + 1000f * Math.tan(Math.toRadians(10.0)).toFloat(), v)
        // Positive yaw looks left: straight ahead appears right of centre.
        val (u2, _) = CameraPose.of(head, CameraExtrinsics(offset = Vec3.ZERO, yawDeg = 10f, pitchDeg = 0f, rollDeg = 0f))!!.project(Vec3(0f, 0f, -2f), k)!!
        assertTrue(u2 > 1624f + 100f)
        // Camera rolled counter-clockwise: the image turns clockwise, a point to the right drops (larger v).
        val (_, v3) = CameraPose.of(head, CameraExtrinsics(offset = Vec3.ZERO, rollDeg = 10f, yawDeg = 0f, pitchDeg = 0f))!!.project(Vec3(1f, 0f, -2f), k)!!
        assertTrue(v3 > 1232f + 50f)
    }

    @Test
    fun cameraFollowsTheHead() {
        // Head turned to look down -X (yaw +90°); offset is in head axes.
        val turned = HeadPose(Vec3(1f, 1.6f, 0f), Vec3(-1f, 0f, 0f), Vec3.UP)
        val cam = CameraPose.of(turned, CameraExtrinsics(offset = Vec3(-0.032f, 0f, -0.08f), yawDeg = 0f, pitchDeg = 0f, rollDeg = 0f))!!
        // Head right is -Z when looking down -X, so "left 3.2 cm" is +Z; forward 8 cm is -X.
        near(1f - 0.08f, cam.origin.x, 1e-4f)
        near(1.6f, cam.origin.y, 1e-4f)
        near(0.032f, cam.origin.z, 1e-4f)
        near(-1f, cam.forward.x, 1e-5f)
    }

    @Test
    fun heartMaskIsTheOutlineInOutputPixels() {
        val f = frame(w = 0.33f, h = 0.3f)
        val p = CaptureGeometry.plan(f, ShapeKind.HEART, head, k, atEye, null)!!
        val mask = p.mask!!
        val xs = mask.map { it.first }
        val ys = mask.map { it.second }
        near(0f, xs.min(), 0.5f); near(p.outWidth.toFloat(), xs.max(), 0.5f)
        near(0f, ys.min(), 0.5f); near(p.outHeight.toFloat(), ys.max(), 0.5f)
        // The heart's point is at the bottom of the output (large y), centred.
        val tip = mask.maxBy { it.second }
        near(p.outWidth / 2f, tip.first, 2f)
        for (kind in ShapeKind.entries) {
            val plan = CaptureGeometry.plan(f, kind, head, k, atEye, null)!!
            assertEquals(kind.name, CaptureGeometry.isRectangular(kind), plan.mask == null)
        }
    }

    @Test
    fun framePartlyOutsideTheImageReportsCoverage() {
        // Edges at x = 1.1…1.9 m, 1 m ahead: u = 2724…3524, the image ends at 3248 (≈ 65 % inside).
        val p = CaptureGeometry.plan(frame(w = 0.8f, h = 0.3f, cx = 1.5f), ShapeKind.RECT, head, k, atEye, null)!!
        assertEquals(0.655f, p.insideFraction, 0.04f)
    }

    @Test
    fun frameBehindOrAtTheEyeHasNoPlan() {
        assertNull(CaptureGeometry.plan(frame(d = -1f), ShapeKind.RECT, head, k, atEye, null))
        assertNull(CaptureGeometry.plan(frame(d = 0.01f), ShapeKind.RECT, head, k, atEye, null))
    }

    @Test
    fun outputIsCappedAtTheMaximumPixelCount() {
        val p = CaptureGeometry.plan(frame(), ShapeKind.RECT, head, k, atEye, null, maxOutputPixels = 30_000)!!
        assertTrue(p.outWidth * p.outHeight <= 30_200)
        assertEquals(400f / 300f, p.outWidth.toFloat() / p.outHeight, 0.02f)
    }

    @Test
    fun intrinsicsAcceptBothStorageOrders() {
        val rowMajor = floatArrayOf(1500f, 0f, 1620f, 0f, 1490f, 1230f, 0f, 0f, 1f)
        val colMajor = floatArrayOf(1500f, 0f, 0f, 0f, 1490f, 0f, 1620f, 1230f, 1f)
        for (m in listOf(rowMajor, colMajor)) {
            val i = assertNotNullAndGet(CameraIntrinsics.fromMatrix(m, 3248, 2464))
            near(1500f, i.fx); near(1490f, i.fy); near(1620f, i.cx); near(1230f, i.cy)
        }
        assertNull(CameraIntrinsics.fromMatrix(FloatArray(9), 3248, 2464))
        assertNull(CameraIntrinsics.fromMatrix(floatArrayOf(1500f, 0f, 9000f, 0f, 1490f, 1230f, 0f, 0f, 1f), 3248, 2464))
    }

    private fun <T> assertNotNullAndGet(v: T?): T {
        assertNotNull(v)
        return v!!
    }

    // --- camera-view hand clearance (R-339) --------------------------------------------------------

    /** No intrusion tolerated (exact clearance geometry). */
    private val strict = CaptureClearanceConfig(intrusionTolerance = 0f)

    /** A legacy 6-joint hand: index straight up from [corner] (6 cm), thumb pointing left (12 cm). */
    private fun finger(corner: Vec3) = HandJoints(
        thumbProximal = corner, thumbDistal = corner + Vec3(-0.06f, 0f, 0f), thumbTip = corner + Vec3(-0.12f, 0f, 0f),
        indexProximal = corner, indexIntermediate = corner + Vec3(0f, 0.03f, 0f), indexTip = corner + Vec3(0f, 0.06f, 0f),
    )

    @Test
    fun withoutHandsTheCropIsTheFrame() {
        val p = CaptureGeometry.plan(frame(0.2f, 0.12f, 0.4f), ShapeKind.RECT, head, k, atEye, null)!!
        assertEquals(CaptureClearance.NONE, p.clearance)
    }

    @Test
    fun cropShrinksAwayFromAFingerInsideTheFrame() {
        // Frame 20 × 12 cm at 0.4 m; an index finger stands inside its left part (x = -8 cm).
        val f = frame(0.2f, 0.12f, 0.4f)
        val hand = finger(Vec3(-0.08f, -0.03f, -0.4f))
        val p = CaptureGeometry.plan(f, ShapeKind.RECT, head, k, atEye, null, hands = listOf(hand), clearanceConfig = strict)!!
        val c = p.clearance
        assertTrue("before ${c.gapBeforePx}", c.gapBeforePx < 0f)
        assertTrue("after ${c.gapAfterPx}", c.gapAfterPx >= -0.5f)
        assertTrue(!c.clamped)
        // Shrinking towards the right edge keeps more than shrinking about the centre would
        // (left edge must clear x = -8 + 0.9 cm: 0.855 vs 0.71).
        assertEquals(0.5f, c.pivotX, 1e-6f)
        assertEquals(0.855f, c.scale, 0.01f)
        // The crop stays inside the frame: its right edge is the frame's right edge.
        val (_, tr, br, _) = p.quad
        near(1624f + 0.1f / 0.4f * 1000f, tr.first, 1f)
        near(1624f + 0.1f / 0.4f * 1000f, br.first, 1f)
        // Same shift for the eye-view outline the Stage draws.
        val (shown, _) = CaptureGeometry.clearedFrame(f, head, k, atEye, null, listOf(hand), strict)!!
        assertEquals(0.1f, shown.center.x + shown.width / 2f, 1e-3f)
        assertEquals(c.scale * 0.2f, shown.width, 1e-4f)
    }

    @Test
    fun aHandAcrossTheMiddleClampsTheCropButStillPlansIt() {
        val f = frame(0.2f, 0.12f, 0.4f)
        // L corner at the centre: index up through the top half, thumb across the left half.
        // The best quadrant keeps < 0.5 of the frame.
        val hand = finger(Vec3(0f, 0f, -0.4f))
        val p = CaptureGeometry.plan(f, ShapeKind.RECT, head, k, atEye, null, hands = listOf(hand))!!
        assertTrue(p.clearance.clamped)
        assertEquals(CaptureClearanceConfig().minScale, p.clearance.scale, 1e-6f)
    }

    @Test
    fun parallaxPutsAHuggingFingerIntoTheCameraViewAndTheCropClearsIt() {
        // The finger is just outside the frame's left edge for the eye (gap ≥ 0 there), but the
        // camera 3.2 cm to the left sees the near finger shifted right, into the (far) frame.
        val f = frame(0.2f, 0.12f, 0.4f)
        val hand = finger(Vec3(-0.11f, -0.03f, -0.4f))
        val eyeGap = CaptureGeometry.eyeGap(f, ShapeKind.RECT, head, listOf(hand), CaptureClearanceConfig().hand)
        assertTrue("eye gap $eyeGap", eyeGap >= 0f)
        val left = CameraExtrinsics(offset = Vec3(-0.032f, 0f, 0f), yawDeg = 0f, pitchDeg = 0f, rollDeg = 0f)
        val p = CaptureGeometry.plan(f, ShapeKind.RECT, head, k, left, sceneDepthM = 3f, hands = listOf(hand), clearanceConfig = strict)!!
        assertTrue("before ${p.clearance.gapBeforePx}", p.clearance.gapBeforePx < 0f)
        assertTrue("after ${p.clearance.gapAfterPx}", p.clearance.gapAfterPx >= -0.5f)
        assertTrue(p.clearance.scale < 1f)
    }

    @Test
    fun loopShapesIgnoreTheCurledFingers() {
        val cfg = CaptureClearanceConfig()
        assertTrue(cfg.handFor(ShapeKind.RECT).otherFingers)
        for (kind in listOf(ShapeKind.CIRCLE, ShapeKind.HEART, ShapeKind.TRIANGLE, ShapeKind.DIAMOND)) {
            assertTrue(!cfg.handFor(kind).otherFingers)
        }
    }

    @Test
    fun aSliverWithinTheToleranceDoesNotShrinkTheCrop() {
        // Frame 20 × 12 cm at 0.4 m (600 px short side); the finger's edge reaches 2 mm (5 px)
        // into its left side: strict shrinks, the default 3 % tolerance (18 px) keeps the frame.
        val f = frame(0.2f, 0.12f, 0.4f)
        val hand = finger(Vec3(-0.111f + 0.002f, -0.03f, -0.4f))
        val strictPlan = CaptureGeometry.plan(f, ShapeKind.RECT, head, k, atEye, null, hands = listOf(hand), clearanceConfig = strict)!!
        assertTrue(strictPlan.clearance.scale < 1f)
        val p = CaptureGeometry.plan(f, ShapeKind.RECT, head, k, atEye, null, hands = listOf(hand))!!
        assertEquals(1f, p.clearance.scale, 1e-6f)
        assertTrue("gap ${p.clearance.gapAfterPx}", p.clearance.gapAfterPx < 0f && p.clearance.gapAfterPx > -0.03f * 300f)
    }

    @Test
    fun framingFromTheCameraRemovesTheParallaxShrink() {
        // Camera 3.2 cm left of the head centre. A frame defined from the camera (framing eye at
        // its optical centre) with a finger hugging its left edge as the camera sees it: the crop
        // is the frame (no parallax), whatever the assumed scene depth.
        val left = CameraExtrinsics(offset = Vec3(-0.032f, 0f, 0f), yawDeg = 0f, pitchDeg = 0f, rollDeg = 0f)
        val fh = CameraPose.framingHead(head, left)
        assertEquals(-0.032f, fh.eye.x, 1e-6f)
        assertEquals(head.position, fh.position) // the camera is still mounted on the real head
        val f = frame(0.2f, 0.12f, 0.4f, cx = -0.032f)
        val hand = finger(Vec3(-0.032f - 0.11f, -0.03f, -0.4f))
        val p = CaptureGeometry.plan(f, ShapeKind.RECT, fh, k, left, sceneDepthM = 3f, hands = listOf(hand), clearanceConfig = strict)!!
        assertEquals(1f, p.clearance.scale, 1e-6f)
        assertTrue("gap ${p.clearance.gapBeforePx}", p.clearance.gapBeforePx >= 0f)
        val literal = CaptureGeometry.plan(f, ShapeKind.RECT, fh, k, left, sceneDepthM = null)!!
        for (i in 0 until 4) {
            near(literal.quad[i].first, p.quad[i].first, 0.5f)
            near(literal.quad[i].second, p.quad[i].second, 0.5f)
        }
        // Framed from the head centre, the same frame and finger need a shrink.
        val fromHead = CaptureGeometry.plan(f, ShapeKind.RECT, head, k, left, sceneDepthM = 3f, hands = listOf(hand), clearanceConfig = strict)!!
        assertTrue(fromHead.clearance.scale < 0.95f)
    }

    @Test
    fun thePhotoAvoidsTheHandsAtTheShutterNotAtLock() {
        val lockL = finger(Vec3(-0.1f, 0f, -0.4f))
        val lockR = finger(Vec3(0.1f, 0f, -0.4f))
        val nowL = finger(Vec3(-0.2f, -0.2f, -0.4f))
        val lock = gesturecamera.core.HandsSnapshot(lockL, lockR, head)
        assertEquals(listOf(nowL), CaptureGeometry.handsToClear(lock, nowL, null).take(1))
        // A hand not tracked at the shutter falls back to its pose at lock.
        assertEquals(listOf(nowL, lockR), CaptureGeometry.handsToClear(lock, nowL, null))
        assertEquals(emptyList<HandJoints>(), CaptureGeometry.handsToClear(null, null, null))
    }
}
