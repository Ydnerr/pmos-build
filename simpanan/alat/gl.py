import re
def edit(path, *pairs):
    s = open(path).read()
    for a, b in pairs:
        assert s.count(a) == 1, (path, s.count(a), a[:90])
        s = s.replace(a, b)
    open(path, "w").write(s)

edit("Cargo.toml", ('''futures = "0.3"
smallvec = "1"
''', '''futures = "0.3"
# already in the tree through wgpu; see src/player/gl.rs
glow = "0.17"
khronos-egl = { version = "6", features = ["dynamic"] }
smallvec = "1"
'''))
s = open("Cargo.lock").read()
i = s.index('name = "streamtube"\n'); j = s.index("\n]\n", i)
own = s[i:j].replace(' "futures",\n', ' "futures",\n "glow",\n').replace(' "image",\n', ' "image",\n "khronos-egl",\n')
assert own.count("glow") == own.count("khronos-egl") == 1
open("Cargo.lock", "w").write(s[:i] + own + s[j:])

edit("vendor/gpui-pre/src/assets.rs", ('''use std::{
    borrow::Cow,
    fmt,
    hash::Hash,
    sync::atomic::{AtomicUsize, Ordering::SeqCst},
};
''', '''use std::{
    any::Any,
    borrow::Cow,
    fmt,
    hash::Hash,
    num::NonZeroU32,
    sync::{
        OnceLock,
        atomic::{AtomicUsize, Ordering::SeqCst},
    },
};

/// The `EGLDisplay` and `EGLContext` that windows are drawn with, where that is OpenGL.
/// A context that shares with it can make a texture for [`RenderImage::from_gl`].
pub static EGL: OnceLock<(usize, usize)> = OnceLock::new();
'''), ('''    pub(crate) scale_factor: f32,
    data: SmallVec<[Frame; 1]>,
}
''', '''    pub(crate) scale_factor: f32,
    data: SmallVec<[Frame; 1]>,
    /// The name of a texture in place of the data, its size, and what to drop with it
    gl: Option<([u8; 4], Size<DevicePixels>, Box<dyn Any + Send + Sync>)>,
}
'''), ('''            scale_factor: 1.0,
            data: data.into(),
        }
    }

    /// Convert this image into a byte slice.
    pub fn as_bytes(&self, frame_index: usize) -> Option<&[u8]> {
''', '''            scale_factor: 1.0,
            data: data.into(),
            gl: None,
        }
    }

    /// An image that is on the graphics card already, in an RGBA texture (see [`EGL`]).
    /// `owner` is dropped with the image.
    pub fn from_gl(texture: NonZeroU32, size: Size<DevicePixels>, owner: impl Any + Send + Sync) -> Self {
        Self {
            gl: Some((texture.get().to_ne_bytes(), size, Box::new(owner))),
            ..Self::new(SmallVec::new())
        }
    }

    /// Convert this image into a byte slice. Of [`Self::from_gl`], it is the name of the texture.
    pub fn as_bytes(&self, frame_index: usize) -> Option<&[u8]> {
        if let Some((texture, ..)) = &self.gl {
            return Some(texture);
        }
'''), ('''    pub fn size(&self, frame_index: usize) -> Size<DevicePixels> {
''', '''    pub fn size(&self, frame_index: usize) -> Size<DevicePixels> {
        if let Some((_, size, _)) = &self.gl {
            return *size;
        }
'''))

edit("vendor/gpui-pre-wgpu/src/wgpu_context.rs", ('''        let backend = WgpuBackend::Native(adapter.get_info().backend);

        Self {
''', '''        let backend = WgpuBackend::Native(adapter.get_info().backend);
        if let Some(gl) = unsafe { device.as_hal::<wgpu::hal::api::Gles>() }
            && let Some(display) = gl.context().raw_display()
        {
            let _ = gpui::EGL.set((display.as_ptr() as usize, gl.context().raw_context() as usize));
        }

        Self {
'''))

edit("vendor/gpui-pre-wgpu/src/wgpu_atlas.rs", ('''use std::{borrow::Cow, ops, sync::Arc};
''', '''use std::{borrow::Cow, num::NonZeroU32, ops, sync::Arc};
'''), ('''        bytes: &[u8],
    ) -> Result<AtlasTile> {
        let tile = self.allocate(size, kind).context("failed to allocate")?;
''', '''        bytes: &[u8],
    ) -> Result<AtlasTile> {
        // Four bytes for more than one pixel: a texture's name, from `RenderImage::from_gl`
        if kind == AtlasTextureKind::Polychrome && size.width.0 * size.height.0 > 1
            && let Ok(name) = bytes.try_into()
        {
            let texture = self.push_texture(size, kind, NonZeroU32::new(u32::from_ne_bytes(name)));
            return texture.allocate(size).context("failed to allocate");
        }
        let tile = self.allocate(size, kind).context("failed to allocate")?;
'''), ('''        let texture = self.push_texture(size, texture_kind);
        texture.allocate(size)
''', '''        let texture = self.push_texture(size, texture_kind, None);
        texture.allocate(size)
'''), ('''        min_size: Size<DevicePixels>,
        kind: AtlasTextureKind,
    ) -> &mut WgpuAtlasTexture {
''', '''        min_size: Size<DevicePixels>,
        kind: AtlasTextureKind,
        gl: Option<NonZeroU32>,
    ) -> &mut WgpuAtlasTexture {
'''), ('''        let own = has_own_texture(min_size);
''', '''        let own = gl.is_some() || has_own_texture(min_size);
'''), ('''        let texture = self.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("atlas"),
''', '''        let descriptor = wgpu::TextureDescriptor {
            label: Some("atlas"),
'''), ('''            usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
            view_formats: &[],
        });

        let view =''', '''            usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
            view_formats: &[],
        };
        let texture = gl
            .and_then(|name| unsafe { borrow_texture(&self.device, name, &descriptor) })
            .unwrap_or_else(|| self.device.create_texture(&descriptor));

        let view ='''), ('''#[derive(Default)]
struct WgpuAtlasStorage {
''', '''/// The texture `name` of a context that shares with ours. Its owner deletes it
unsafe fn borrow_texture(
    device: &wgpu::Device,
    name: NonZeroU32,
    descriptor: &wgpu::TextureDescriptor<'_>,
) -> Option<wgpu::Texture> {
    let in_use = wgpu::TextureUses::RESOURCE;
    let hal = wgpu::hal::TextureDescriptor {
        label: None,
        size: descriptor.size,
        mip_level_count: 1,
        sample_count: 1,
        dimension: descriptor.dimension,
        format: descriptor.format,
        usage: in_use,
        memory_flags: wgpu::hal::MemoryFlags::empty(),
        view_formats: Vec::new(),
    };
    unsafe {
        let texture = device.as_hal::<wgpu::hal::api::Gles>()?.texture_from_raw(name, &hal, Some(Box::new(|| {})));
        Some(device.create_texture_from_hal::<wgpu::hal::api::Gles>(texture, descriptor, in_use))
    }
}

#[derive(Default)]
struct WgpuAtlasStorage {
'''))
