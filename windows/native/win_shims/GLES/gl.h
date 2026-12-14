// SPDX-License-Identifier: GPL-3.0-or-later
// Minimal GLES1 compatibility header for headless/Godot-backed Windows native core.
#pragma once
#include <cstdint>

typedef unsigned int GLenum;
typedef unsigned char GLboolean;
typedef unsigned int GLbitfield;
typedef signed char GLbyte;
typedef short GLshort;
typedef int GLint;
typedef int GLsizei;
typedef unsigned char GLubyte;
typedef unsigned short GLushort;
typedef unsigned int GLuint;
typedef float GLfloat;
typedef float GLclampf;
typedef void GLvoid;

#ifndef GL_NO_ERROR
#define GL_NO_ERROR 0
#endif
#define GL_TEXTURE_2D 0x0DE1
#define GL_RGBA 0x1908
#define GL_UNSIGNED_BYTE 0x1401
#define GL_FLOAT 0x1406
#define GL_UNSIGNED_SHORT 0x1403
#define GL_TEXTURE_MIN_FILTER 0x2801
#define GL_TEXTURE_MAG_FILTER 0x2800
#define GL_TEXTURE_WRAP_S 0x2802
#define GL_TEXTURE_WRAP_T 0x2803
#define GL_LINEAR 0x2601
#define GL_NEAREST 0x2600
#define GL_LINEAR_MIPMAP_LINEAR 0x2703
#define GL_CLAMP_TO_EDGE 0x812F
#define GL_TEXTURE_ENV 0x2300
#define GL_TEXTURE_ENV_MODE 0x2200
#define GL_MODULATE 0x2100
#define GL_MAX_TEXTURE_SIZE 0x0D33
#define GL_ONE 1
#define GL_SRC_ALPHA 0x0302
#define GL_ONE_MINUS_SRC_ALPHA 0x0303
#define GL_VERTEX_ARRAY 0x8074
#define GL_TEXTURE_COORD_ARRAY 0x8078
#define GL_COLOR_ARRAY 0x8076
#define GL_TRIANGLE_STRIP 0x0005
#define GL_TRIANGLES 0x0004
#define GL_LINES 0x0001
#define GL_POINTS 0x0000
#define GL_BLEND 0x0BE2
#define GL_COLOR_BUFFER_BIT 0x4000
#define GL_PERSPECTIVE_CORRECTION_HINT 0x0C50
#define GL_FASTEST 0x1101
#define GL_SMOOTH 0x1D01

inline void glGenTextures(GLsizei n, GLuint* ids) {
    if (!ids) return;
    for (GLsizei i = 0; i < n; ++i) ids[i] = 0;
}
inline void glDeleteTextures(GLsizei, const GLuint*) {}
inline void glBindTexture(GLenum, GLuint) {}
inline void glTexParameteri(GLenum, GLenum, GLint) {}
inline void glTexEnvi(GLenum, GLenum, GLint) {}
inline void glTexImage2D(GLenum, GLint, GLint, GLsizei, GLsizei, GLint, GLenum, GLenum, const GLvoid*) {}
inline void glTexSubImage2D(GLenum, GLint, GLint, GLint, GLsizei, GLsizei, GLenum, GLenum, const GLvoid*) {}
inline void glGetIntegerv(GLenum pname, GLint* params) {
    if (params && pname == GL_MAX_TEXTURE_SIZE) *params = 4096;
}
inline GLenum glGetError() { return GL_NO_ERROR; }
inline void glEnable(GLenum) {}
inline void glDisable(GLenum) {}
inline void glColor4f(GLfloat, GLfloat, GLfloat, GLfloat) {}
inline void glBlendFunc(GLenum, GLenum) {}
inline void glEnableClientState(GLenum) {}
inline void glDisableClientState(GLenum) {}
inline void glTexCoordPointer(GLint, GLenum, GLsizei, const GLvoid*) {}
inline void glVertexPointer(GLint, GLenum, GLsizei, const GLvoid*) {}
inline void glColorPointer(GLint, GLenum, GLsizei, const GLvoid*) {}
inline void glDrawArrays(GLenum, GLint, GLsizei) {}
inline void glDrawElements(GLenum, GLsizei, GLenum, const GLvoid*) {}
inline void glLineWidth(GLfloat) {}
inline void glHint(GLenum, GLenum) {}
inline void glShadeModel(GLenum) {}
inline void glClear(GLbitfield) {}
inline void glLoadIdentity() {}
inline void glPushMatrix() {}
inline void glPopMatrix() {}
inline void glTranslatef(GLfloat, GLfloat, GLfloat) {}
inline void glScalef(GLfloat, GLfloat, GLfloat) {}
