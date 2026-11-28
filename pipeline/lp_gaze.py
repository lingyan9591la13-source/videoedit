"""LivePortrait-based gaze redirection (comparison test only).
The source frame is cropped and re-rendered by LivePortrait with the eyeball keypoints shifted (the pupil control used by
ComfyUI-AdvancedLivePortrait), then pasted back either as the whole face ('full') or only inside the eye openings ('eyes')."""
import os, sys, numpy as np, cv2, torch
SCR = os.environ['SCR']; LP = f'{SCR}/lp/LivePortrait'
sys.path.insert(0, LP)
from src.config.inference_config import InferenceConfig
from src.config.crop_config import CropConfig
from src.live_portrait_wrapper import LivePortraitWrapper
from src.utils.cropper import Cropper
from src.utils.crop import prepare_paste_back, paste_back
torch.set_num_threads(4)

class LP:
    def __init__(self):
        self.inf = InferenceConfig(flag_force_cpu=True, flag_use_half_precision=False)
        self.crop_cfg = CropConfig(flag_force_cpu=True) if 'flag_force_cpu' in CropConfig.__dataclass_fields__ else CropConfig()
        self.w = LivePortraitWrapper(self.inf)
        self.cropper = Cropper(crop_cfg=self.crop_cfg, flag_force_cpu=True)
        self.mask_cache = {}

    def render(self, img_rgb, pupil_x=0.0, pupil_y=0.0, lid_comp=True):
        """returns (re-rendered 512 crop, M_c2o) for one frame with the pupils moved.
        lid_comp: AdvancedLivePortrait's eyelid compensation for vertical pupil moves (eyes -= pupil_y / 2 on keypoints
        11/13/15/16). Without it a vertical pupil move drags the upper lids with it."""
        ret = self.cropper.crop_source_image(img_rgb, self.crop_cfg)
        I_s = self.w.prepare_source(ret['img_crop_256x256'])
        info = self.w.get_kp_info(I_s)
        f_s = self.w.extract_feature_3d(I_s)
        x_s = self.w.transform_keypoint(info)
        exp = info['exp'].clone()
        # pupil control as in AdvancedLivePortrait (eyeball keypoints 11 and 15)
        if pupil_x > 0:
            exp[0, 11, 0] += pupil_x * 0.0007; exp[0, 15, 0] += pupil_x * 0.001
        else:
            exp[0, 11, 0] += pupil_x * 0.001; exp[0, 15, 0] += pupil_x * 0.0007
        exp[0, 11, 1] += pupil_y * -0.001; exp[0, 15, 1] += pupil_y * -0.001
        if lid_comp and pupil_y:
            eyes = -pupil_y / 2.
            exp[0, 11, 1] += eyes * -0.001; exp[0, 13, 1] += eyes * 0.0003
            exp[0, 15, 1] += eyes * -0.001; exp[0, 16, 1] += eyes * 0.0003
        info2 = dict(info); info2['exp'] = exp
        x_d = self.w.transform_keypoint(info2)
        x_d = self.w.stitching(x_s, x_d)
        out = self.w.warp_decode(f_s, x_s, x_d)
        return self.w.parse_output(out['out'])[0], ret['M_c2o']

    def paste_full(self, img_rgb, I_p, M):
        H, W = img_rgb.shape[:2]
        mask = prepare_paste_back(self.inf.mask_crop, M, dsize=(W, H))
        return paste_back(I_p, M, img_rgb, mask)

    @staticmethod
    def eye_mask(lm, shape, feather=5):
        """soft mask covering the two eye openings (MediaPipe face-mesh contours), slightly dilated."""
        RIGHT = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
        LEFT = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]
        m = np.zeros(shape[:2], np.float32)
        for idx in (RIGHT, LEFT):
            cv2.fillPoly(m, [np.round(lm[idx, :2]).astype(np.int32)], 1.0, lineType=cv2.LINE_AA)
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        return cv2.GaussianBlur(m, (0, 0), feather)[..., None]
